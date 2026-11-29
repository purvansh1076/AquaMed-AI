"""
AquaMediAI — Conformal Prediction & Uncertainty Quantification Engine
======================================================================
Provides mathematically sound prediction intervals for water demand estimation
using Split Conformal Prediction (Vovk et al., 2005; Angelopoulos & Bates, 2021).

Outputs:
  - Point estimate (XGBoost water demand in m³)
  - Empirical 90% target prediction interval [Q_lower, Q_upper]
  - Agronomic physical consistency limits
  - Calibration provenance and statistical-status metadata

Threshold provenance
--------------------
The served threshold is loaded from ``evaluation_results.json``. The calibration
partition is the *validation* split (``dataset.n_val``). It is **not** an untouched
calibration set: ``trainer.train_xgboost`` passes ``(X_val, y_val)`` through
``eval_set`` with ``early_stopping_rounds=20``, so the validation split selects the
boosting iteration (``best_iteration``) that is kept. The same records are then
used to compute the residual quantile. Gradient parameters are fitted on ``train``
only, but the *model* was selected on ``val``, so those residuals are
selection-contaminated and the exchangeability premise of split conformal
prediction does not hold for the served model.

Consequence: this module reports an **empirical** interval. It does not claim a
distribution-free finite-sample coverage guarantee, and ``guarantee_status``
never asserts one for artifact-backed calibration.

Statistically sound partition (not implemented here; would require retraining)
-----------------------------------------------------------------------------
  1. training data                    — gradient fitting only
  2. model-selection / early-stopping — iteration and hyper-parameter choice
  3. untouched calibration data       — residual quantile only
  4. independent final test data      — coverage measurement only
Until partitions 2 and 3 are distinct and the artifacts are regenerated, no
finite-sample guarantee may be claimed for this predictor.

Non-conformity scores
---------------------
Two score definitions exist and they are **not** interchangeable:

  * ``m3_absolute_residual``            — order statistic of |y - y_hat| in m³.
                                          Served default (``use_normalized=False``).
  * ``m3_area_normalized_residual``     — order statistic of |y - y_hat| / s(A).
                                          Research / group-conditional path
                                          (``use_normalized=True``).

Exact finite-sample order statistic
-----------------------------------
For n calibration observations and miscoverage ``alpha``, split conformal uses
``k = ceil((n + 1) * (1 - alpha))`` and the k-th smallest score ``s_(k)``.
When ``k > n`` no finite threshold can satisfy the guarantee; the interval is
reported as unavailable instead of silently falling back to the sample maximum.
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass
from typing import Any, Dict, Optional

import numpy as np

from app.config import get_settings

logger = logging.getLogger(__name__)

# DEPLOYED threshold, recorded in evaluation_results.json as
# ``conformal.q_hat_m3 = 45.68``. This is NOT the exact order statistic: recomputing
# the 406th smallest absolute residual of the served XGBoost model on the 450-record
# validation split gives 44.583988 m³, and the interpolated quantile (np.quantile at
# k/n = 406/450) gives 44.676646 m³, i.e. 44.68 m³ at two decimals. The recorded
# 45.68 is therefore a leading-digit transcription error of 44.68 (see
# docs/audits/phase-u8-4-statistical-honesty-remediation/THRESHOLD_RECONCILIATION.md).
#
# It is deliberately NOT corrected here: artifact provenance is frozen, and the
# recorded value is the conservative one (unscaled test coverage 90.24% vs 90.02% at
# the exact statistic). The value is pinned by tests so the discrepancy cannot drift.
DEFAULT_Q_HAT_M3 = 45.68
# Area-normalised non-conformity quantile from the same procedure and the same
# XGBoost residuals: np.quantile(|r| / s(A), 406/450) = 25.661027, recorded as 25.661.
# This exact match is what proves both stored thresholds came from the XGBoost model.
DEFAULT_Q_NORM_M3 = 25.6610

# ─── Threshold unit identifiers ───────────────────────────────────────────────
THRESHOLD_UNITS_ABSOLUTE = "m3_absolute_residual"
THRESHOLD_UNITS_NORMALIZED = "m3_area_normalized_residual"

# ─── Interval constructions ───────────────────────────────────────────────────
CONSTRUCTION_ABSOLUTE = "absolute_residual_x_area_scale"
CONSTRUCTION_NORMALIZED = "normalized_residual_x_area_scale"

# ─── Statistical guarantee status ─────────────────────────────────────────────
#: Nominal split-conformal validity. Reachable only when the caller both supplied the
#: calibration arrays *and* explicitly attested that they are an independent,
#: exchangeable calibration split (``declare_independent_calibration=True``).
GUARANTEE_NOMINAL = "nominal_exchangeability_assumed"
#: Caller-supplied calibration arrays whose independence was **not** declared. A
#: supplied array is not evidence of an independent calibration split, so the
#: interval is empirical only: no nominal exchangeability claim is made.
GUARANTEE_EXPLICIT_UNCERTIFIED = "empirical_calibration_provenance_unverified"
#: Interval uses a heteroscedastic area multiplier outside the strict split-conformal
#: construction; it is conservative in practice but carries no finite-sample guarantee.
GUARANTEE_HEURISTIC = "heuristic_area_scaled_no_finite_sample_guarantee"
#: Artifact-derived calibration whose split also performed model selection
#: (early stopping). Empirically calibrated, but with no formal finite-sample
#: guarantee; this label deliberately does not claim exchangeability.
GUARANTEE_EMPIRICAL = "empirical_calibration_model_selection_exposed"
#: Calibration sample size could not be established, so no guarantee can be claimed.
GUARANTEE_UNVERIFIED = "unverified"
#: Calibration data is missing, invalid, or too small to form an interval.
GUARANTEE_UNAVAILABLE = "unavailable"

# ─── Model-selection exposure ─────────────────────────────────────────────────
#: The calibration split also selected the model (early stopping on ``val``).
EXPOSURE_MODEL_SELECTION = "val_split_used_for_model_selection"
#: Calibration arrays were supplied by the caller; no exposure is declared by us.
EXPOSURE_NONE = "none_declared"
#: Provenance could not be determined.
EXPOSURE_UNKNOWN = "unknown"

# ─── Result status ────────────────────────────────────────────────────────────
STATUS_SUCCESS = "SUCCESS"
STATUS_INSUFFICIENT = "INSUFFICIENT_CALIBRATION_DATA"

#: Describes the *construction*, never a statistical guarantee. The statistical
#: claim lives only in ``guarantee_status`` so the two can never contradict each other.
METHOD_NAME = "Split Conformal Prediction (Empirical Calibration; Area-Scaled Interval)"

#: Calibration partition identifier recorded in ``evaluation_results.json``.
CALIBRATION_PARTITION = "val"
CALIBRATION_ARTIFACT = "evaluation_results.json"


def minimum_calibration_size(confidence_level: float) -> int:
    """Smallest calibration sample size admitting a finite split-conformal threshold.

    ``k = ceil((n + 1)(1 - alpha)) <= n`` is equivalent to ``n >= (1 - alpha) / alpha``.
    """
    alpha = 1.0 - float(confidence_level)
    if not (0.0 < alpha < 1.0):
        return 1
    # The epsilon absorbs binary floating-point error: 0.9 / 0.1 evaluates to
    # 9.000000000000002, which would otherwise round up to an off-by-one 10.
    return max(1, int(math.ceil((1.0 - alpha) / alpha - 1e-9)))


def finite_sample_order_statistic_index(n: int, alpha: float) -> Optional[int]:
    """1-based order-statistic index ``k = ceil((n + 1)(1 - alpha))``.

    Returns ``None`` when ``n <= 0``, ``alpha`` is outside ``(0, 1)``, or ``k > n``
    — the regime in which the maximum observed score cannot deliver the requested
    finite-sample coverage (maximum attainable coverage is ``n / (n + 1)``).
    """
    if n <= 0 or alpha <= 0.0 or alpha >= 1.0:
        return None
    k = int(math.ceil((n + 1) * (1.0 - alpha)))
    if k > n:
        return None
    return k


@dataclass(frozen=True)
class CalibrationProvenance:
    """Origin and unit basis of the deployed conformal threshold."""

    q_hat_m3: Optional[float] = None
    q_norm_m3: Optional[float] = None
    confidence_level: float = 0.90
    sample_size: Optional[int] = None
    partition: Optional[str] = None
    artifact: Optional[str] = None
    source: str = "unknown"  # "artifact" | "fallback_default" | "unknown"
    selection_exposure: str = EXPOSURE_UNKNOWN

    @property
    def is_artifact_backed(self) -> bool:
        return self.source == "artifact"


def load_calibration_provenance() -> CalibrationProvenance:
    """Load the deployed threshold and its calibration provenance from disk.

    Values are validated before use. Missing ``dataset.n_val`` is reported as an
    unknown calibration size rather than being replaced by a fabricated count.
    """
    try:
        path = get_settings().model_dir_path / CALIBRATION_ARTIFACT
        with path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError(f"{CALIBRATION_ARTIFACT} is not a JSON object")

        conformal = data.get("conformal") or {}
        if not isinstance(conformal, dict):
            raise ValueError("conformal block is not a JSON object")

        raw_q_hat = conformal.get("q_hat_m3", data.get("conformal_q_hat_m3"))
        raw_q_norm = conformal.get("q_norm_m3")
        raw_confidence = conformal.get("confidence_level", 0.90)

        confidence = float(raw_confidence)
        if not (0.0 < confidence < 1.0):
            raise ValueError(f"confidence_level {confidence!r} outside (0, 1)")

        q_hat = float(raw_q_hat) if raw_q_hat is not None else None
        if q_hat is None or not math.isfinite(q_hat) or q_hat <= 0.0:
            raise ValueError(f"q_hat_m3 {raw_q_hat!r} is not a finite positive number")

        q_norm: Optional[float] = None
        if raw_q_norm is not None:
            candidate = float(raw_q_norm)
            q_norm = candidate if math.isfinite(candidate) and candidate > 0.0 else None

        dataset = data.get("dataset") or {}
        raw_n = dataset.get("n_val") if isinstance(dataset, dict) else None
        sample_size: Optional[int] = None
        if isinstance(raw_n, (int, float)) and not isinstance(raw_n, bool):
            if float(raw_n).is_integer() and int(raw_n) > 0:
                sample_size = int(raw_n)

        logger.info(
            "Loaded conformal provenance from %s: q_hat=%.4f m3, n_cal=%s, partition=%s",
            path,
            q_hat,
            sample_size,
            CALIBRATION_PARTITION if sample_size else None,
        )
        return CalibrationProvenance(
            q_hat_m3=q_hat,
            q_norm_m3=q_norm,
            confidence_level=confidence,
            sample_size=sample_size,
            partition=CALIBRATION_PARTITION if sample_size is not None else None,
            artifact=CALIBRATION_ARTIFACT,
            source="artifact",
            selection_exposure=EXPOSURE_MODEL_SELECTION,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Could not load conformal calibration provenance from %s (%s); "
            "falling back to documented default threshold with UNKNOWN calibration size "
            "and no claim of a finite-sample guarantee.",
            CALIBRATION_ARTIFACT,
            exc,
        )
        return CalibrationProvenance(
            artifact=CALIBRATION_ARTIFACT,
            source="fallback_default",
            partition=None,
            sample_size=None,
            selection_exposure=EXPOSURE_UNKNOWN,
        )


_DEFAULT_PROVENANCE: Optional[CalibrationProvenance] = None


def default_calibration_provenance() -> CalibrationProvenance:
    """Process-wide cached provenance (avoids re-reading the artifact per request)."""
    global _DEFAULT_PROVENANCE
    if _DEFAULT_PROVENANCE is None:
        _DEFAULT_PROVENANCE = load_calibration_provenance()
    return _DEFAULT_PROVENANCE


class ConformalPredictor:
    """Split conformal predictor for crop water demand regression."""

    def __init__(
        self,
        q_hat: Optional[float] = None,
        q_norm: Optional[float] = None,
        confidence_level: Optional[float] = None,
        use_normalized: bool = False,
        calibration_sample_size: Optional[int] = None,
        calibration_partition: Optional[str] = None,
        provenance: Optional[CalibrationProvenance] = None,
        declare_independent_calibration: bool = False,
    ) -> None:
        prov = provenance if provenance is not None else default_calibration_provenance()
        self.provenance = prov

        self.confidence_level = float(
            confidence_level if confidence_level is not None else prov.confidence_level
        )
        self.use_normalized = use_normalized

        self.q_hat = float(q_hat) if q_hat is not None else (
            prov.q_hat_m3 if prov.q_hat_m3 is not None else DEFAULT_Q_HAT_M3
        )
        self.q_norm = float(q_norm) if q_norm is not None else (
            prov.q_norm_m3 if prov.q_norm_m3 is not None else DEFAULT_Q_NORM_M3
        )

        if calibration_sample_size is not None:
            self.calibration_sample_size: Optional[int] = int(calibration_sample_size)
            self.provenance_source = "explicit"
            self.calibration_partition = calibration_partition
            # A caller-supplied array is not proof of an independent calibration
            # split. Unless the caller attests independence, the exposure is
            # unknown and no nominal exchangeability claim may be made.
            self.calibration_declared_independent = bool(declare_independent_calibration)
            self.calibration_selection_exposure = (
                EXPOSURE_NONE if self.calibration_declared_independent else EXPOSURE_UNKNOWN
            )
        else:
            self.calibration_declared_independent = False
            self.calibration_sample_size = prov.sample_size
            self.provenance_source = prov.source
            self.calibration_partition = (
                calibration_partition if calibration_partition is not None else prov.partition
            )
            self.calibration_selection_exposure = prov.selection_exposure

        self.threshold_units = (
            THRESHOLD_UNITS_NORMALIZED if use_normalized else THRESHOLD_UNITS_ABSOLUTE
        )
        self.interval_construction = (
            CONSTRUCTION_NORMALIZED if use_normalized else CONSTRUCTION_ABSOLUTE
        )

    # ─── Helpers ──────────────────────────────────────────────────────────────

    @property
    def threshold(self) -> float:
        """The single source of truth for the active calibration threshold."""
        return self.q_norm if self.use_normalized else self.q_hat

    def guarantee_status(self) -> str:
        """Statistical status of the interval this predictor would emit.

        Never claims a finite-sample guarantee for artifact-backed calibration: that
        split also selected the served model through early stopping.
        """
        n = self.calibration_sample_size
        required = minimum_calibration_size(self.confidence_level)
        if n is None:
            return GUARANTEE_UNVERIFIED
        if n < required:
            return GUARANTEE_UNAVAILABLE
        if not np.isfinite(self.threshold) or self.threshold <= 0.0:
            return GUARANTEE_UNAVAILABLE
        if not self.use_normalized:
            return GUARANTEE_HEURISTIC
        if self.provenance_source == "explicit":
            # Supplying an array is not evidence that it is an independent
            # calibration split; only an explicit attestation earns the nominal label.
            if self.calibration_declared_independent:
                return GUARANTEE_NOMINAL
            return GUARANTEE_EXPLICIT_UNCERTIFIED
        return GUARANTEE_EMPIRICAL

    def _base_payload(self, point_prediction_m3: float, crop_type: Optional[str],
                      is_critical: bool, area_scale: float) -> Dict[str, Any]:
        return {
            "predicted_demand_m3": round(point_prediction_m3, 2),
            "point_prediction_m3": round(point_prediction_m3, 2),
            "confidence_level": self.confidence_level,
            "is_critical_stage": is_critical,
            "crop_type": crop_type,
            "group_conditional_guarantee": False,
            "calibration_sample_size": self.calibration_sample_size,
            "calibration_partition": self.calibration_partition,
            "provenance_source": self.provenance_source,
            "calibration_selection_exposure": self.calibration_selection_exposure,
            "threshold_units": self.threshold_units,
            "interval_construction": self.interval_construction,
            "required_calibration_size": minimum_calibration_size(self.confidence_level),
            "area_scale_factor": round(area_scale, 4),
            "method": METHOD_NAME,
        }

    # ─── Public API ───────────────────────────────────────────────────────────

    def predict_interval(
        self,
        point_prediction_m3: float,
        farm_area_ha: float = 1.0,
        growth_stage: str = "vegetative",
        crop_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Compute a conformal prediction interval around the point prediction.

        Parameters
        ----------
        point_prediction_m3 : float
            Predicted irrigation demand from ML model in physical m³.
        farm_area_ha : float
            Farm parcel size in hectares.
        growth_stage : str
            Current crop physiological stage.
        crop_type : Optional[str]
            Optional crop/group identifier (pass-through metadata only).

        Returns
        -------
        dict with bound values, coverage metadata and calibration provenance.
        Non-finite bounds (``float('inf')``) are used only for the unavailable
        state and are serialized as JSON ``null`` by the FastAPI response layer.
        """
        # Area-dependent heteroscedastic scaling factor s(A) (Lei et al., 2018).
        area_scale = 0.8 + 0.2 * max(0.5, min(5.0, farm_area_ha))

        critical_stages = {"flowering", "fruit_formation", "vegetative"}
        is_critical = growth_stage.lower() in critical_stages

        base = self._base_payload(point_prediction_m3, crop_type, is_critical, area_scale)
        threshold = self.threshold
        required = base["required_calibration_size"]
        n = self.calibration_sample_size

        # ── Invalid / missing threshold ───────────────────────────────────────
        if threshold is None or not np.isfinite(threshold) or threshold <= 0.0:
            return {
                **base,
                "lower_bound_m3": 0.0,
                "upper_bound_m3": float("inf"),
                "interval_width_m3": float("inf"),
                "coverage_type": "unavailable",
                "calibration_source": None,
                "fallback_reason": "INVALID_CALIBRATION_THRESHOLD",
                "status": STATUS_INSUFFICIENT,
                "guarantee_status": GUARANTEE_UNAVAILABLE,
                "interpretation": (
                    "Prediction interval unavailable: the calibration threshold is "
                    "missing, non-finite or non-positive, so no coverage claim is made."
                ),
            }

        # ── Insufficient calibration sample size (CP-01) ──────────────────────
        if n is not None and n < required:
            return {
                **base,
                "lower_bound_m3": 0.0,
                "upper_bound_m3": float("inf"),
                "interval_width_m3": float("inf"),
                "coverage_type": "unavailable",
                # No interval exists, so it must not claim a calibration source.
                "calibration_source": None,
                "fallback_reason": "INSUFFICIENT_CALIBRATION_DATA",
                "status": STATUS_INSUFFICIENT,
                "guarantee_status": GUARANTEE_UNAVAILABLE,
                "interpretation": (
                    f"Prediction interval unavailable: {n} calibration observations are "
                    f"available but at least {required} are required for a "
                    f"{int(self.confidence_level * 100)}% finite-sample guarantee."
                ),
            }

        # ── Interval construction ─────────────────────────────────────────────
        scaled_threshold = threshold * area_scale
        lower = max(0.0, round(point_prediction_m3 - scaled_threshold, 2))
        upper = round(point_prediction_m3 + scaled_threshold, 2)
        width = round(upper - lower, 2)

        # Single source of truth: the emitted interval can never claim more than
        # ``guarantee_status()`` supports.
        guarantee = self.guarantee_status()

        if guarantee == GUARANTEE_NOMINAL:
            interpretation = (
                f"With nominal {int(self.confidence_level * 100)}% marginal statistical confidence "
                f"(global calibration, N={n}; group-conditional coverage not guaranteed), "
                f"actual field crop water requirement lies between {lower} m³ and {upper} m³."
            )
        elif guarantee == GUARANTEE_HEURISTIC:
            interpretation = (
                f"Nominal {int(self.confidence_level * 100)}% marginal target with a "
                f"heteroscedastic area-scaled threshold (global calibration, N={n}; "
                f"area scaling sits outside the strict split-conformal guarantee, and "
                f"group-conditional coverage is not guaranteed): actual field crop water "
                f"requirement is estimated between {lower} m³ and {upper} m³."
            )
        elif guarantee == GUARANTEE_EMPIRICAL:
            interpretation = (
                f"Empirically calibrated {int(self.confidence_level * 100)}% target "
                f"(global calibration, N={n}; normalised residual score, area-scaled "
                f"reconstruction). No distribution-free finite-sample guarantee is "
                f"claimed: the calibration split also selected the model during "
                f"training. Estimated field crop water requirement lies between "
                f"{lower} m³ and {upper} m³."
            )
        elif guarantee == GUARANTEE_EXPLICIT_UNCERTIFIED:
            interpretation = (
                f"Empirical calibration from caller-supplied arrays (N={n}); "
                f"independent calibration provenance is not established, so the "
                f"{int(self.confidence_level * 100)}% level is descriptive rather "
                f"than guaranteed. Estimated field crop water requirement lies "
                f"between {lower} m³ and {upper} m³."
            )
        else:
            interpretation = (
                f"Calibration sample size is unknown, so the nominal "
                f"{int(self.confidence_level * 100)}% coverage target is unverified. "
                f"Using the artifact-derived threshold, the field crop water requirement "
                f"is estimated between {lower} m³ and {upper} m³."
            )

        return {
            **base,
            "lower_bound_m3": lower,
            "upper_bound_m3": upper,
            "interval_width_m3": width,
            "coverage_type": "marginal",
            "calibration_source": "global",
            "fallback_reason": None,
            "status": STATUS_SUCCESS,
            "guarantee_status": guarantee,
            "interpretation": interpretation,
        }


# Global instance initialised with artifact-derived threshold and its provenance.
conformal_predictor = ConformalPredictor()
