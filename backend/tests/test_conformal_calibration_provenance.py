"""Phase U8.2 — calibration provenance, unit basis and finite-sample boundary tests.

These tests cover issue D1 (calibration sample-size provenance) and D3 (normalised
versus physical-unit consistency) without modifying or regenerating any model
artifact: alternative artifacts are fabricated in ``tmp_path`` and the loader is
pointed at them through a stubbed settings object.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from app.ml import conformal_predictor as cp_module
from app.ml.conformal_predictor import (
    CONSTRUCTION_ABSOLUTE,
    CONSTRUCTION_NORMALIZED,
    DEFAULT_Q_HAT_M3,
    DEFAULT_Q_NORM_M3,
    GUARANTEE_EXPLICIT_UNCERTIFIED,
    GUARANTEE_HEURISTIC,
    GUARANTEE_NOMINAL,
    GUARANTEE_UNAVAILABLE,
    GUARANTEE_UNVERIFIED,
    STATUS_INSUFFICIENT,
    STATUS_SUCCESS,
    THRESHOLD_UNITS_ABSOLUTE,
    THRESHOLD_UNITS_NORMALIZED,
    CalibrationProvenance,
    ConformalPredictor,
    finite_sample_order_statistic_index,
    load_calibration_provenance,
    minimum_calibration_size,
)


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _write_artifact(tmp_path: Path, payload: dict) -> SimpleNamespace:
    path = tmp_path / "evaluation_results.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return SimpleNamespace(model_dir_path=tmp_path)


def _patch_settings(monkeypatch, settings) -> None:
    monkeypatch.setattr(cp_module, "get_settings", lambda: settings)


def _payload(q_hat=45.68, q_norm=25.661, confidence=0.9, n_val=450, include_conformal_block=True):
    data = {"dataset": {"n_total": 3000, "n_train": 2099, "n_val": n_val, "n_test": 451}}
    if include_conformal_block:
        conformal = {"q_hat_m3": q_hat, "confidence_level": confidence}
        if q_norm is not None:
            conformal["q_norm_m3"] = q_norm
        data["conformal"] = conformal
    return data


# ─── D1: provenance is derived from the artifact, never invented ─────────────


def test_provenance_loads_served_threshold_and_calibration_size():
    """The real repository artifact must yield q_hat=45.68 m3 with n_cal=450."""
    prov = load_calibration_provenance()

    assert prov.source == "artifact"
    assert prov.is_artifact_backed is True
    assert prov.q_hat_m3 == pytest.approx(45.68)
    assert prov.q_norm_m3 == pytest.approx(25.661)
    assert prov.confidence_level == pytest.approx(0.90)
    # Calibration count comes from the held-out validation split, not from train/test.
    assert prov.sample_size == 450
    assert prov.partition == "val"
    assert prov.artifact == "evaluation_results.json"


def test_provenance_sample_size_differs_from_train_and_test_sizes():
    """Guard against confusing train/test/total size with the calibration size."""
    prov = load_calibration_provenance()
    artifact = json.loads(
        (cp_module.get_settings().model_dir_path / "evaluation_results.json").read_text(
            encoding="utf-8"
        )
    )
    dataset = artifact["dataset"]

    assert prov.sample_size == dataset["n_val"]
    assert prov.sample_size != dataset["n_train"]
    assert prov.sample_size != dataset["n_test"]
    assert prov.sample_size != dataset["n_total"]


def test_provenance_missing_artifact_reports_unknown_calibration_size(tmp_path, monkeypatch):
    """A missing artifact must not fabricate N=450."""
    _patch_settings(monkeypatch, SimpleNamespace(model_dir_path=tmp_path))

    prov = load_calibration_provenance()

    assert prov.source == "fallback_default"
    assert prov.is_artifact_backed is False
    assert prov.sample_size is None
    assert prov.partition is None
    assert prov.q_hat_m3 is None


def test_provenance_missing_n_val_keeps_threshold_but_unknown_size(tmp_path, monkeypatch):
    payload = _payload()
    payload["dataset"].pop("n_val")
    _patch_settings(monkeypatch, _write_artifact(tmp_path, payload))

    prov = load_calibration_provenance()

    assert prov.source == "artifact"
    assert prov.q_hat_m3 == pytest.approx(45.68)
    assert prov.sample_size is None
    assert prov.partition is None


@pytest.mark.parametrize(
    "bad_q_hat",
    [None, 0.0, -1.0, float("inf"), float("nan"), "not-a-number"],
)
def test_provenance_rejects_invalid_threshold(tmp_path, monkeypatch, bad_q_hat):
    payload = _payload()
    if bad_q_hat is None:
        payload["conformal"].pop("q_hat_m3")
    else:
        payload["conformal"]["q_hat_m3"] = bad_q_hat
    _patch_settings(monkeypatch, _write_artifact(tmp_path, payload))

    prov = load_calibration_provenance()

    assert prov.source == "fallback_default"
    assert prov.q_hat_m3 is None
    assert prov.sample_size is None


@pytest.mark.parametrize("bad_confidence", [0.0, 1.0, 1.5, -0.2])
def test_provenance_rejects_inconsistent_confidence_level(tmp_path, monkeypatch, bad_confidence):
    _patch_settings(monkeypatch, _write_artifact(tmp_path, _payload(confidence=bad_confidence)))

    prov = load_calibration_provenance()

    assert prov.source == "fallback_default"
    assert prov.sample_size is None


def test_provenance_rejects_missing_conformal_block(tmp_path, monkeypatch):
    _patch_settings(
        monkeypatch, _write_artifact(tmp_path, _payload(include_conformal_block=False))
    )

    prov = load_calibration_provenance()

    assert prov.source == "fallback_default"
    assert prov.q_hat_m3 is None


def test_provenance_accepts_legacy_flat_key(tmp_path, monkeypatch):
    payload = {"dataset": {"n_val": 120}, "conformal_q_hat_m3": 12.5}
    _patch_settings(monkeypatch, _write_artifact(tmp_path, payload))

    prov = load_calibration_provenance()

    assert prov.source == "artifact"
    assert prov.q_hat_m3 == pytest.approx(12.5)
    assert prov.sample_size == 120


# ─── D1: what the predictor does when provenance is unknown or insufficient ──


def test_predictor_reports_unverified_when_calibration_size_unknown():
    prov = CalibrationProvenance(
        q_hat_m3=None, q_norm_m3=None, sample_size=None, source="fallback_default"
    )
    predictor = ConformalPredictor(provenance=prov)

    interval = predictor.predict_interval(100.0, farm_area_ha=1.0)

    assert interval["status"] == STATUS_SUCCESS
    assert interval["guarantee_status"] == GUARANTEE_UNVERIFIED
    assert interval["calibration_sample_size"] is None
    assert interval["provenance_source"] == "fallback_default"
    # The artifact fallback threshold stays operationally usable.
    assert math.isfinite(interval["upper_bound_m3"])
    assert interval["lower_bound_m3"] <= 100.0 <= interval["upper_bound_m3"]


@pytest.mark.parametrize("n", [0, 1, 5, 8])
def test_predictor_flags_insufficient_calibration(n):
    predictor = ConformalPredictor(calibration_sample_size=n)

    interval = predictor.predict_interval(100.0, farm_area_ha=1.0)

    assert interval["status"] == STATUS_INSUFFICIENT
    assert interval["coverage_type"] == "unavailable"
    assert interval["guarantee_status"] == GUARANTEE_UNAVAILABLE
    assert interval["fallback_reason"] == "INSUFFICIENT_CALIBRATION_DATA"
    assert interval["lower_bound_m3"] == 0.0
    assert math.isinf(interval["upper_bound_m3"])
    assert math.isinf(interval["interval_width_m3"])


def test_predictor_boundary_nine_is_sufficient():
    """n = 9 is the exact boundary for alpha = 0.10 (k = 9 <= 9)."""
    predictor = ConformalPredictor(calibration_sample_size=9)

    interval = predictor.predict_interval(100.0, farm_area_ha=1.0)

    assert interval["status"] == STATUS_SUCCESS
    assert interval["guarantee_status"] == GUARANTEE_HEURISTIC


@pytest.mark.parametrize("bad_threshold", [float("inf"), float("nan"), 0.0, -5.0])
def test_predictor_rejects_invalid_threshold(bad_threshold):
    predictor = ConformalPredictor(q_hat=bad_threshold, calibration_sample_size=450)

    interval = predictor.predict_interval(100.0, farm_area_ha=1.0)

    assert interval["status"] == STATUS_INSUFFICIENT
    assert interval["fallback_reason"] == "INVALID_CALIBRATION_THRESHOLD"
    assert interval["guarantee_status"] == GUARANTEE_UNAVAILABLE
    assert math.isinf(interval["upper_bound_m3"])


# ─── CP-01: finite-sample order statistics ───────────────────────────────────


@pytest.mark.parametrize("confidence,expected", [(0.90, 9), (0.95, 19), (0.80, 4), (0.50, 1)])
def test_minimum_calibration_size(confidence, expected):
    assert minimum_calibration_size(confidence) == expected


@pytest.mark.parametrize("alpha", [0.05, 0.10, 0.20, 0.50])
@pytest.mark.parametrize("n", [0, 1, 2, 5, 8, 9, 10, 19, 30, 100, 450])
def test_order_statistic_index_none_iff_k_exceeds_n(n, alpha):
    k = finite_sample_order_statistic_index(n, alpha)
    expected_k = math.ceil((n + 1) * (1 - alpha)) if n > 0 else None

    if n <= 0 or expected_k is None or expected_k > n:
        assert k is None
    else:
        assert k == expected_k
        assert k <= n


@pytest.mark.parametrize("alpha", [0.05, 0.10, 0.20])
def test_order_statistic_index_rejects_invalid_alpha(alpha):
    assert finite_sample_order_statistic_index(100, alpha) is not None
    assert finite_sample_order_statistic_index(100, 0.0) is None
    assert finite_sample_order_statistic_index(100, 1.0) is None
    assert finite_sample_order_statistic_index(100, -0.1) is None
    assert finite_sample_order_statistic_index(100, 1.1) is None


def test_exact_order_statistic_is_not_interpolated():
    """The k-th smallest score must be selected exactly, not linearly interpolated."""
    from app.ml.group_conformal import GroupConformalPredictor

    scores = np.array([10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0])
    # alpha=0.20, n=10 -> k = ceil(11 * 0.80) = 9 -> s_(9) = 90.0
    q, n, k = GroupConformalPredictor._compute_conformal_quantile(scores, 0.20)

    assert (n, k) == (10, 9)
    assert q == 90.0
    # np.quantile(0.9) interpolates to 91.0 between 90 and 100; the exact
    # order statistic must not do that.
    assert float(np.quantile(scores, 0.9)) == pytest.approx(91.0)
    assert q != pytest.approx(float(np.quantile(scores, 0.9)))


def test_order_statistic_ignores_ties_and_non_finite_scores():
    from app.ml.group_conformal import GroupConformalPredictor

    scores = np.array(
        [5.0, 5.0, 5.0, 10.0, 10.0, 10.0, 20.0, 20.0, 20.0, np.nan, np.inf, -np.inf]
    )
    q, n, k = GroupConformalPredictor._compute_conformal_quantile(scores, 0.10)

    assert n == 9
    assert k == 9
    assert q == 20.0


def test_order_statistic_all_non_finite_is_unavailable():
    from app.ml.group_conformal import GroupConformalPredictor

    q, n, k = GroupConformalPredictor._compute_conformal_quantile(
        np.array([np.nan, np.inf]), 0.10
    )

    assert (n, k) == (0, None)
    assert math.isinf(q)


# ─── D3: normalised versus physical units must never be conflated ────────────


def test_threshold_units_and_construction_are_explicit():
    physical = ConformalPredictor(calibration_sample_size=450)
    normalized = ConformalPredictor(use_normalized=True, calibration_sample_size=450)

    assert physical.threshold_units == THRESHOLD_UNITS_ABSOLUTE
    assert physical.interval_construction == CONSTRUCTION_ABSOLUTE
    assert physical.threshold == pytest.approx(DEFAULT_Q_HAT_M3)

    assert normalized.threshold_units == THRESHOLD_UNITS_NORMALIZED
    assert normalized.interval_construction == CONSTRUCTION_NORMALIZED
    assert normalized.threshold == pytest.approx(DEFAULT_Q_NORM_M3)


def test_only_declared_normalised_construction_claims_nominal_guarantee():
    """Only an explicitly declared independent calibration split earns the nominal label.

    The served physical path is area-scaled, so it is labelled heuristic. The
    normalised path is nominal only when the caller attests independence: passing an
    array is not evidence that the array is an independent calibration split.
    """
    physical = ConformalPredictor(calibration_sample_size=450)
    undeclared = ConformalPredictor(use_normalized=True, calibration_sample_size=450)
    declared = ConformalPredictor(
        use_normalized=True,
        calibration_sample_size=450,
        declare_independent_calibration=True,
    )

    assert physical.predict_interval(100.0)["guarantee_status"] == GUARANTEE_HEURISTIC
    assert (
        undeclared.predict_interval(100.0)["guarantee_status"]
        == GUARANTEE_EXPLICIT_UNCERTIFIED
    )
    assert declared.predict_interval(100.0)["guarantee_status"] == GUARANTEE_NOMINAL


def test_area_scale_is_applied_exactly_once():
    """Half-width must equal threshold * s(A); never threshold * s(A)^2."""
    for area in (0.5, 1.0, 2.5, 5.0):
        predictor = ConformalPredictor(q_hat=10.0, calibration_sample_size=450)
        interval = predictor.predict_interval(100.0, farm_area_ha=area)
        expected_scale = 0.8 + 0.2 * max(0.5, min(5.0, area))

        assert interval["area_scale_factor"] == pytest.approx(expected_scale, abs=1e-4)
        assert interval["interval_width_m3"] == pytest.approx(
            2 * 10.0 * expected_scale, abs=0.02
        )
        assert interval["upper_bound_m3"] - 100.0 == pytest.approx(
            10.0 * expected_scale, abs=0.02
        )


def test_normalised_thresholds_are_physically_reconstructible():
    """q_norm * s(A) reproduces a physical half-width in m3 from the same calibration.

    Validated numerically against the deployed artifacts: the normalised order
    statistic (25.66 m3) times the area scale bracket the served physical
    threshold (45.68 m3) at unit area, confirming both are m3-valued and that
    they are not numerically interchangeable.
    """
    normalized = ConformalPredictor(use_normalized=True, calibration_sample_size=450)

    at_unit_area = normalized.predict_interval(100.0, farm_area_ha=1.0)
    physical_half_width = at_unit_area["upper_bound_m3"] - 100.0

    assert physical_half_width == pytest.approx(DEFAULT_Q_NORM_M3, abs=0.02)
    assert physical_half_width != pytest.approx(DEFAULT_Q_HAT_M3, abs=1.0)
    # Both thresholds are expressed in m3; only the score definition differs.
    assert normalized.threshold_units == THRESHOLD_UNITS_NORMALIZED
    assert "m3" in normalized.threshold_units


def test_served_threshold_is_conservative_relative_to_exact_order_statistic():
    """Documented discrepancy: the artifact threshold exceeds the exact s_(406).

    Recomputing the split-conformal order statistic on the seeded calibration
    split yields ~44.58 m3 for the served XGBoost model, whereas the artifact
    records 45.68 m3. The artifact is therefore conservative, not exact; this
    test pins the recorded value so the discrepancy cannot drift silently.
    """
    prov = load_calibration_provenance()
    exact_order_statistic_m3 = 44.583988

    assert prov.q_hat_m3 > exact_order_statistic_m3
    assert prov.q_hat_m3 / exact_order_statistic_m3 < 1.05
