"""Phase U8.4 — statistical honesty and calibration-provenance regression tests.

These tests lock in the corrections made after the U8.3 independent audit:

  F1  the validation split is used for XGBoost early stopping, so the calibration
      residuals are model-selection contaminated and no finite-sample guarantee
      may be claimed;
  F2  the emitted ``method`` string must never re-introduce a guarantee claim that
      ``guarantee_status`` denies;
  F5  an unavailable interval must not report a calibration source.

Everything here inspects real serialized responses or real module source, never a
hand-written dictionary that merely restates the constants.
"""

from __future__ import annotations

import inspect
import json
import math

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml import conformal_predictor as cp_module
from app.ml import group_conformal as gc_module
from app.ml import trainer as trainer_module
from app.ml.conformal_predictor import (
    EXPOSURE_MODEL_SELECTION,
    EXPOSURE_NONE,
    EXPOSURE_UNKNOWN,
    GUARANTEE_EMPIRICAL,
    GUARANTEE_EXPLICIT_UNCERTIFIED,
    GUARANTEE_UNVERIFIED,
    GUARANTEE_HEURISTIC,
    GUARANTEE_NOMINAL,
    GUARANTEE_UNAVAILABLE,
    METHOD_NAME,
    ConformalPredictor,
    default_calibration_provenance,
)
from app.ml.group_conformal import GroupConformalPredictor

ENDPOINT = "/api/v1/predictions/conformal-interval"

#: Substrings that would assert a distribution-free / finite-sample guarantee.
GUARANTEE_CLAIM_MARKERS = ("Distribution-Free", "distribution-free", "Finite-Sample Guarantee")


# ─── F1: training provenance is what the docs now say it is ──────────────────


def test_xgboost_training_uses_validation_split_for_early_stopping():
    """The calibration split is also the model-selection split (F1 evidence)."""
    source = inspect.getsource(trainer_module.train_xgboost)

    assert "eval_set=[(X_val, y_val)]" in source
    assert "early_stopping_rounds" in trainer_module.XGB_PARAMS
    assert trainer_module.XGB_PARAMS["early_stopping_rounds"] > 0


def test_training_docstring_does_not_claim_an_untouched_validation_split():
    """The module docstring may not imply that val was untouched by model selection."""
    source = inspect.getsource(trainer_module)
    lowered = source.lower()

    assert "never fits on" not in lowered
    assert "never fitted on" not in lowered


def test_calibration_module_documents_model_selection_exposure():
    """The predictor docstring must state the early-stopping exposure explicitly."""
    doc = cp_module.__doc__ or ""

    assert "early_stopping_rounds" in doc
    assert "selection-contaminated" in doc
    # The future, statistically sound partition must be spelled out.
    assert "untouched calibration" in doc


def test_calibration_provenance_records_model_selection_exposure():
    prov = default_calibration_provenance()

    assert prov.source == "artifact"
    assert prov.selection_exposure == EXPOSURE_MODEL_SELECTION


# ─── F2: no contradictory guarantee metadata ─────────────────────────────────


@pytest.mark.parametrize("text", [METHOD_NAME, gc_module.GLOBAL_METHOD, gc_module.GROUP_METHOD])
def test_method_names_do_not_assert_a_guarantee(text):
    for marker in GUARANTEE_CLAIM_MARKERS:
        assert marker not in text
    assert text


def test_served_predictor_never_claims_a_guarantee():
    iv = ConformalPredictor().predict_interval(100.0, farm_area_ha=1.0)

    assert iv["guarantee_status"] == GUARANTEE_HEURISTIC
    assert "Guarantee" not in iv["method"]
    assert "distribution-free" not in iv["interpretation"].lower()


def test_artifact_backed_normalised_path_is_empirical_not_nominal():
    """Artifact calibration was exposed to model selection => no nominal claim."""
    artifact_backed = ConformalPredictor(use_normalized=True)

    assert artifact_backed.calibration_selection_exposure == EXPOSURE_MODEL_SELECTION
    assert artifact_backed.guarantee_status() == GUARANTEE_EMPIRICAL
    assert artifact_backed.predict_interval(100.0)["guarantee_status"] == GUARANTEE_EMPIRICAL


def test_explicit_calibration_arrays_alone_do_not_claim_nominal_validity():
    """Supplying arrays is not proof of an independent calibration split (U8.5)."""
    explicit = ConformalPredictor(use_normalized=True, calibration_sample_size=450)

    assert explicit.calibration_selection_exposure == EXPOSURE_UNKNOWN
    assert explicit.guarantee_status() == GUARANTEE_EXPLICIT_UNCERTIFIED


def test_declared_independent_calibration_may_claim_nominal_validity():
    """Only an explicit caller attestation of independence earns the nominal label."""
    declared = ConformalPredictor(
        use_normalized=True,
        calibration_sample_size=450,
        declare_independent_calibration=True,
    )

    assert declared.calibration_selection_exposure == EXPOSURE_NONE
    assert declared.guarantee_status() == GUARANTEE_NOMINAL


def test_guarantee_labels_are_mutually_distinct():
    labels = {
        GUARANTEE_NOMINAL,
        GUARANTEE_HEURISTIC,
        GUARANTEE_EMPIRICAL,
        GUARANTEE_EXPLICIT_UNCERTIFIED,
        GUARANTEE_UNVERIFIED,
        GUARANTEE_UNAVAILABLE,
    }
    assert len(labels) == 6


def test_interpretation_matches_guarantee_status_for_every_state():
    """A heuristic/empirical interval must not describe itself as guaranteed."""
    artifact = ConformalPredictor()
    declared = ConformalPredictor(
        use_normalized=True,
        calibration_sample_size=450,
        declare_independent_calibration=True,
    )
    uncertified = ConformalPredictor(use_normalized=True, calibration_sample_size=450)

    heuristic = artifact.predict_interval(100.0)
    nominal = declared.predict_interval(100.0)
    unverified = uncertified.predict_interval(100.0)

    assert "not guaranteed" in heuristic["interpretation"]
    assert "no finite-sample guarantee" not in nominal["interpretation"].lower()
    # An undeclared calibration array must say so, and must not call itself guaranteed.
    assert uncertified.guarantee_status() == GUARANTEE_EXPLICIT_UNCERTIFIED
    assert "not established" in unverified["interpretation"]
    assert "guaranteed" not in unverified["interpretation"].split("rather than")[0]


# ─── Serialized responses, not internal constants ────────────────────────────


@pytest.fixture(scope="module")
def client():
    from tests.auth_helpers import guest_headers

    return TestClient(app, headers=guest_headers())


@pytest.fixture(scope="module")
def token(client):
    res = client.post("/api/v1/auth/guest-session")
    assert res.status_code == 200
    return res.json()["access_token"]


def _post(client, token, **overrides):
    payload = {
        "predicted_demand_m3": 120.0,
        "farm_area_ha": 2.0,
        "growth_stage": "flowering",
        "crop_type": "sugarcane",
    }
    payload.update(overrides)
    return client.post(ENDPOINT, json=payload, headers={"Authorization": f"Bearer {token}"})


def test_serialized_response_method_agrees_with_guarantee_status(client, token):
    res = _post(client, token)

    assert res.status_code == 200
    raw = res.text
    assert "Infinity" not in raw and "NaN" not in raw
    data = json.loads(raw)

    for marker in GUARANTEE_CLAIM_MARKERS:
        assert marker not in data["method"]
    assert data["guarantee_status"] == GUARANTEE_HEURISTIC
    assert data["calibration_selection_exposure"] == EXPOSURE_MODEL_SELECTION
    assert data["threshold_units"] == "m3_absolute_residual"


def test_serialized_unavailable_interval_reports_null_calibration_source(
    client, token, monkeypatch
):
    """An interval that does not exist must not name a calibration source (F5)."""
    from app.ml.conformal_predictor import conformal_predictor as served

    monkeypatch.setattr(served, "calibration_sample_size", 4)

    res = _post(client, token)

    assert res.status_code == 200
    raw = res.text
    assert "Infinity" not in raw and "NaN" not in raw
    data = json.loads(raw)
    assert data["coverage_type"] == "unavailable"
    assert data["calibration_source"] is None
    assert data["upper_bound_m3"] is None
    assert data["guarantee_status"] == GUARANTEE_UNAVAILABLE


def test_serialized_response_carries_selection_exposure(client, token):
    data = _post(client, token).json()

    exposure = data["calibration_selection_exposure"]
    assert exposure in {EXPOSURE_MODEL_SELECTION, EXPOSURE_NONE, EXPOSURE_UNKNOWN}
    assert exposure != EXPOSURE_NONE  # the served path is artifact-backed


# ─── F5: unavailable intervals must not claim a calibration source ───────────


def test_unavailable_global_interval_reports_no_calibration_source():
    predictor = ConformalPredictor(calibration_sample_size=4)
    iv = predictor.predict_interval(100.0)

    assert iv["coverage_type"] == "unavailable"
    assert iv["guarantee_status"] == GUARANTEE_UNAVAILABLE
    assert iv["calibration_source"] is None
    assert math.isinf(iv["upper_bound_m3"])


def test_unavailable_group_interval_reports_no_calibration_source():
    gcp = GroupConformalPredictor(confidence_level=0.90, min_group_size=5)
    residuals = [5.0, 10.0, 15.0, 20.0, 25.0]
    gcp.calibrate(residuals, [1.0] * 5, ["a"] * 5)

    iv = gcp.predict_interval(100.0, farm_area_ha=1.0, group="a")

    assert iv["status"] == "INSUFFICIENT_CALIBRATION_DATA"
    assert iv["coverage_type"] == "unavailable"
    assert iv["calibration_source"] is None


def test_group_conformal_artifact_defaults_claim_no_guarantee():
    """Uncalibrated group component: artifact threshold, but nothing verified."""
    gcp = GroupConformalPredictor()

    iv = gcp.predict_interval(100.0, farm_area_ha=1.0)

    assert gcp.is_calibrated is False
    assert iv["guarantee_status"] == GUARANTEE_UNVERIFIED
    assert iv["calibration_source"] == "artifact_default"
    assert "Guarantee" not in iv["method"]
    assert "finite-sample guarantee" not in iv["method"]


def test_group_conformal_calibrated_arrays_require_declared_independence():
    """Supplying arrays alone must not earn the nominal group label (U8.5)."""
    undeclared = GroupConformalPredictor(confidence_level=0.90, min_group_size=5)
    undeclared.calibrate([10.0] * 20, [1.0] * 20, ["a"] * 20)

    iv = undeclared.predict_interval(100.0, farm_area_ha=1.0, group="a")

    assert iv["guarantee_status"] == GUARANTEE_EXPLICIT_UNCERTIFIED
    assert iv["calibration_selection_exposure"] == EXPOSURE_UNKNOWN


def test_group_conformal_declared_arrays_keep_nominal_label():
    declared = GroupConformalPredictor(confidence_level=0.90, min_group_size=5)
    declared.calibrate(
        [10.0] * 20, [1.0] * 20, ["a"] * 20, declare_independent_calibration=True
    )

    iv = declared.predict_interval(100.0, farm_area_ha=1.0, group="a")

    assert iv["guarantee_status"] == GUARANTEE_NOMINAL
    assert iv["calibration_selection_exposure"] == EXPOSURE_NONE


# ─── F5: dead code removed, not merely unused ────────────────────────────────


def test_legacy_threshold_loader_is_gone():
    assert not hasattr(cp_module, "_load_q_hat_from_artifacts")


def test_group_predictor_has_no_unused_base_predictor():
    source = inspect.getsource(gc_module)

    assert not hasattr(GroupConformalPredictor(), "_base")
    # The *import* must be gone; the class name GroupConformalPredictor remains.
    assert "\n    ConformalPredictor,\n" not in source
    assert "import math" not in source


# ─── Threshold pinning (artifact intentionally unchanged) ───────────────────


def test_recorded_threshold_is_pinned_and_conservative():
    prov = default_calibration_provenance()

    assert prov.q_hat_m3 == pytest.approx(45.68)
    assert prov.q_norm_m3 == pytest.approx(25.661)
    # Recomputed exact 406th order statistic of the XGBoost val residuals.
    assert prov.q_hat_m3 > 44.583988
    # Recorded q_hat is not the normalised quantile re-scaled at unit area.
    assert abs(prov.q_hat_m3 - prov.q_norm_m3) > 1.0
