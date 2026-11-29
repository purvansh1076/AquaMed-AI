"""
AquaMedi AI - Group-conditional conformal prediction (Phase E & Phase U7.3 / U8.2 Remediation)
==============================================================================================
Provides area-normalised split-conformal-style prediction intervals with
group-conditional calibration and explicit statistical-status metadata. No
distribution-free finite-sample guarantee is claimed for artifact-derived
calibration, because the calibration split also selected the served model.

Remediations applied
--------------------
  - CP-01: Disallow clamping the quantile level to 1.0 when
           k = ceil((n + 1) * (1 - alpha)) > n. When the calibration sample size is
           insufficient (n < (1 - alpha) / alpha) no finite threshold can satisfy the
           guarantee; the method returns None / inf and flags INSUFFICIENT_CALIBRATION_DATA.
  - CP-02: Expose transparent metadata (coverage_type, group_conditional_guarantee,
           calibration_source, calibration_sample_size, fallback_reason, status)
           whenever group fallback to the global quantile occurs, preventing false
           group-conditional confidence assertions.
  - U8.2:  Threshold units and interval construction are stated explicitly. This
           predictor calibrates on the **area-normalised** non-conformity score
           |y - yhat| / s(A), which is NOT interchangeable with the served
           physical-unit threshold in ``conformal_predictor`` (q_hat in m³).
           It is therefore a research / validation component and is deliberately
           not wired into the production prediction path (see U8.2 "Option B").
           ``group_conditional_guarantee`` denotes that the interval was calibrated
           on the group's own scores; it is not a proof of conditional coverage, and
           ``min_group_size`` is a practical heuristic rather than a guarantee.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np

from app.ml.conformal_predictor import (
    CONSTRUCTION_NORMALIZED,
    EXPOSURE_MODEL_SELECTION,
    EXPOSURE_NONE,
    EXPOSURE_UNKNOWN,
    GUARANTEE_EMPIRICAL,
    GUARANTEE_EXPLICIT_UNCERTIFIED,
    GUARANTEE_NOMINAL,
    GUARANTEE_UNAVAILABLE,
    GUARANTEE_UNVERIFIED,
    METHOD_NAME,
    STATUS_INSUFFICIENT,
    STATUS_SUCCESS,
    THRESHOLD_UNITS_NORMALIZED,
    CalibrationProvenance,
    DEFAULT_Q_NORM_M3,
    default_calibration_provenance,
    finite_sample_order_statistic_index,
    minimum_calibration_size,
)

#: Group-conditional construction; the statistic itself is never called a guarantee.
GROUP_METHOD = "Group-Conditional Split Conformal Prediction (Area-Normalized Residual)"
#: Pooled fallback is the same empirical construction as the served predictor.
GLOBAL_METHOD = METHOD_NAME


class GroupConformalPredictor:
    """Group-conditional split conformal predictor with explicit statistical status.

    No finite-sample guarantee is claimed for artifact-derived calibration: the
    validation split also selected the served XGBoost model through early stopping.

    Calibration scores are ``|y - yhat| / s(A)`` (area-normalised). Intervals are
    reconstructed in physical m³ by multiplying the calibrated quantile by ``s(A)``,
    which is the statistically coherent normalised split-conformal construction.
    """

    def __init__(
        self,
        confidence_level: float = 0.90,
        min_group_size: int = 30,
        provenance: Optional[CalibrationProvenance] = None,
    ) -> None:
        prov = provenance if provenance is not None else default_calibration_provenance()
        self.provenance = prov
        self.confidence_level = confidence_level
        self.min_group_size = min_group_size
        self.group_q: Dict[str, float] = {}
        self.group_n: Dict[str, int] = {}
        self.group_k: Dict[str, Optional[int]] = {}

        # Artifact-derived defaults; the calibration sample size is never invented.
        self.global_q: float = (
            prov.q_norm_m3 if prov.q_norm_m3 is not None else DEFAULT_Q_NORM_M3
        )
        self.global_n: Optional[int] = prov.sample_size
        self.calibration_partition: Optional[str] = prov.partition
        self.provenance_source: str = prov.source
        self.global_k: Optional[int] = finite_sample_order_statistic_index(
            self.global_n, 1.0 - confidence_level
        ) if self.global_n else None
        self.is_calibrated: bool = False
        # Set by ``calibrate`` when the caller attests that the supplied arrays
        # form an independent calibration split.
        self.calibration_declared_independent: bool = False

    # ─── Finite-sample order statistics ───────────────────────────────────────

    @staticmethod
    def _finite_sample_order_statistic_index(n: int, alpha: float) -> Optional[int]:
        """1-based conformal order-statistic index ``k = ceil((n + 1)(1 - alpha))``.

        Returns ``None`` when ``n <= 0``, ``alpha`` is outside ``(0, 1)``, or ``k > n``.
        In the latter case the largest score only attains coverage ``n / (n + 1)``,
        which is below ``1 - alpha`` — no finite threshold satisfies the guarantee.
        """
        return finite_sample_order_statistic_index(n, alpha)

    @staticmethod
    def _finite_sample_quantile_level(n: int, alpha: float) -> Optional[float]:
        """Finite-sample quantile level ``k / n``, or ``None`` when insufficient."""
        k = finite_sample_order_statistic_index(n, alpha)
        if k is None:
            return None
        return k / n

    @classmethod
    def _compute_conformal_quantile(
        cls, scores: np.ndarray, alpha: float
    ) -> Tuple[float, int, Optional[int]]:
        """Exact discrete order statistic ``(threshold, n, k)``.

        Non-finite scores are discarded. Returns ``(inf, n, None)`` when the
        calibration sample is too small to form the order statistic.
        """
        clean = np.asarray(scores, dtype=float).ravel()
        clean = clean[np.isfinite(clean)]
        n = int(len(clean))
        k = finite_sample_order_statistic_index(n, alpha)
        if k is None or n == 0:
            return float("inf"), n, None

        sorted_scores = np.sort(clean)
        return float(sorted_scores[k - 1]), n, k

    # ─── Calibration ──────────────────────────────────────────────────────────

    def calibrate(
        self,
        residuals: np.ndarray,
        scales: np.ndarray,
        groups: np.ndarray,
        declare_independent_calibration: bool = False,
    ) -> None:
        """Calibrate global and group-conditional non-conformity thresholds.

        Parameters
        ----------
        residuals : np.ndarray
            Absolute regression residuals ``|y - y_hat|``.
        scales : np.ndarray
            Normalising scale factors ``s(A)`` (dimensionless).
        groups : np.ndarray
            Group identifiers for each calibration sample.
        declare_independent_calibration : bool
            The caller's assertion that these arrays are an independent,
            exchangeable calibration split. Supplying arrays alone does not earn the
            nominal exchangeability label; without this attestation the result is
            reported as empirical calibration with unverified provenance.

        Notes
        -----
        Empty inputs yield an infinite global threshold and an unavailability
        status rather than an error or a fabricated value.
        """
        res = np.asarray(residuals, dtype=float).ravel()
        sc = np.clip(np.asarray(scales, dtype=float).ravel(), 1e-6, None)
        grp = np.asarray(groups).ravel()
        alpha = 1.0 - self.confidence_level

        if res.size != sc.size:
            raise ValueError(
                f"residuals ({res.size}) and scales ({sc.size}) must have equal length"
            )
        if grp.size not in (0, res.size):
            raise ValueError(f"groups ({grp.size}) must match residuals ({res.size})")

        scores = res / sc

        # Global calibration
        self.global_q, self.global_n, self.global_k = self._compute_conformal_quantile(scores, alpha)
        self.group_q.clear()
        self.group_n.clear()
        self.group_k.clear()

        # Group-conditional calibration
        if grp.size:
            for g in np.unique(grp):
                g_str = str(g)
                mask = grp == g
                n_g = int(mask.sum())
                self.group_n[g_str] = n_g
                if n_g >= self.min_group_size:
                    q_g, _, k_g = self._compute_conformal_quantile(scores[mask], alpha)
                    if np.isfinite(q_g):
                        self.group_q[g_str] = q_g
                        self.group_k[g_str] = k_g

        self.is_calibrated = True
        self.calibration_partition = "provided_calibration_arrays"
        self.provenance_source = "explicit"
        self.calibration_declared_independent = bool(declare_independent_calibration)

    # ─── Prediction ───────────────────────────────────────────────────────────

    def _resolve(self, g_key: Optional[str]) -> Tuple[float, str, bool, str, Optional[int], Optional[str]]:
        """Return (threshold, coverage_type, group_guarantee, source, n, fallback_reason)."""
        if g_key is not None and g_key in self.group_q:
            return (
                self.group_q[g_key],
                "group_specific",
                True,
                "group",
                self.group_n.get(g_key, 0),
                None,
            )

        if g_key is not None:
            if g_key in self.group_n and self.group_n[g_key] < self.min_group_size:
                reason = "INSUFFICIENT_GROUP_SAMPLE_SIZE"
            elif g_key in self.group_n:
                reason = "INSUFFICIENT_CALIBRATION_DATA"
            elif not self.is_calibrated:
                reason = "CALIBRATION_NOT_RUN"
            else:
                reason = "UNKNOWN_GROUP"
            return self.global_q, "marginal_fallback", False, "global", self.global_n, reason

        reason = "NO_GROUP_SPECIFIED" if self.is_calibrated else "CALIBRATION_NOT_RUN"
        return self.global_q, "marginal_fallback", False, "global", self.global_n, reason

    def predict_interval(
        self,
        point_prediction_m3: float,
        farm_area_ha: float = 1.0,
        group: Optional[str] = None,
        growth_stage: str = "vegetative",
    ) -> Dict[str, Any]:
        """Construct a conformal prediction interval with group calibration transparency."""
        g_key = str(group) if group is not None else None
        area_scale = 0.8 + 0.2 * max(0.5, min(5.0, farm_area_ha))
        required = minimum_calibration_size(self.confidence_level)
        n_available = self.group_n.get(g_key) if g_key in self.group_n else self.global_n

        q, coverage_type, group_guarantee, cal_source, cal_size, fallback_reason = self._resolve(g_key)

        if not self.is_calibrated and g_key is None:
            cal_source = "artifact_default"

        if not np.isfinite(q):
            status = STATUS_INSUFFICIENT
            coverage_type = "unavailable"
            group_guarantee = False
            # No interval exists, so it must not claim a calibration source.
            cal_source = None
            lower, upper, width = 0.0, float("inf"), float("inf")
            fallback_reason = fallback_reason or "INSUFFICIENT_CALIBRATION_DATA"
            guarantee_status = GUARANTEE_UNAVAILABLE
            interpretation = (
                f"Prediction interval unavailable: {cal_size if cal_size is not None else 0} "
                f"calibration observations are insufficient for a "
                f"{int(self.confidence_level * 100)}% finite-sample guarantee "
                f"(at least {required} required)."
            )
        else:
            status = STATUS_SUCCESS
            scaled_q = q * area_scale
            lower = max(0.0, round(point_prediction_m3 - scaled_q, 2))
            upper = round(point_prediction_m3 + scaled_q, 2)
            width = round(upper - lower, 2)

            if not self.is_calibrated:
                guarantee_status = GUARANTEE_UNVERIFIED
            elif cal_size is not None and cal_size < required:
                guarantee_status = GUARANTEE_UNAVAILABLE
            elif self.provenance_source == "explicit":
                # A supplied array is not evidence of an independent calibration
                # split; only an explicit attestation earns the nominal label.
                guarantee_status = (
                    GUARANTEE_NOMINAL
                    if self.calibration_declared_independent
                    else GUARANTEE_EXPLICIT_UNCERTIFIED
                )
            else:
                # Artifact-derived scores came from a split that also selected the
                # model, so only empirical calibration may be claimed.
                guarantee_status = GUARANTEE_EMPIRICAL

            if coverage_type == "group_specific":
                interpretation = (
                    f"With nominal {int(self.confidence_level * 100)}% group-specific calibration "
                    f"for '{g_key}' (N={cal_size}): actual field crop water requirement lies "
                    f"between {lower} m³ and {upper} m³. This is not a proof of "
                    f"group-conditional coverage — it holds only if samples within '{g_key}' "
                    f"are exchangeable and the calibration set is representative."
                )
            elif g_key is not None:
                interpretation = (
                    f"Using pooled/global calibration (N={cal_size}); group-specific coverage "
                    f"for '{g_key}' is not established{'' if fallback_reason is None else f' ({fallback_reason})'}. "
                    f"Nominal {int(self.confidence_level * 100)}% marginal target: estimated field "
                    f"crop water requirement lies between {lower} m³ and {upper} m³."
                )
            else:
                interpretation = (
                    f"Using pooled/global calibration (N={cal_size}); group-specific coverage is "
                    f"not established. Nominal {int(self.confidence_level * 100)}% marginal target: "
                    f"estimated field crop water requirement lies between {lower} m³ and {upper} m³."
                )

        critical_stages = {"flowering", "fruit_formation", "vegetative"}
        is_critical = growth_stage.lower() in critical_stages

        return {
            "predicted_demand_m3": round(point_prediction_m3, 2),
            "lower_bound_m3": lower,
            "upper_bound_m3": upper,
            "interval_width_m3": width,
            "confidence_level": self.confidence_level,
            "is_critical_stage": is_critical,
            "group": g_key,
            "coverage_type": coverage_type,
            "group_conditional_guarantee": group_guarantee,
            "calibration_source": cal_source,
            "calibration_sample_size": n_available if n_available is not None else cal_size,
            "calibration_partition": self.calibration_partition,
            "provenance_source": self.provenance_source,
            "calibration_selection_exposure": (
                EXPOSURE_NONE
                if self.is_calibrated and self.calibration_declared_independent
                else (
                    EXPOSURE_UNKNOWN
                    if self.is_calibrated
                    else (
                        EXPOSURE_MODEL_SELECTION
                        if self.provenance_source == "artifact"
                        else EXPOSURE_UNKNOWN
                    )
                )
            ),
            "threshold_units": THRESHOLD_UNITS_NORMALIZED,
            "interval_construction": CONSTRUCTION_NORMALIZED,
            "required_calibration_size": required,
            "area_scale_factor": round(area_scale, 4),
            "fallback_reason": fallback_reason,
            "status": status,
            "guarantee_status": guarantee_status,
            "method": (
                GROUP_METHOD
                if coverage_type == "group_specific"
                else GLOBAL_METHOD
            ),
            "interpretation": interpretation,
        }


# Global singleton (research/validation component; not wired into production predictions).
group_conformal_predictor = GroupConformalPredictor()
