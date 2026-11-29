"""Phase U8.5 — final remediation regression tests.

These lock in the rules introduced by the comprehensive final remediation:

  R3  caller-supplied calibration arrays must not *automatically* qualify for
      ``nominal_exchangeability_assumed``;
  R4  a supplied array is not proof that the split is an independent calibration set;
  R5  when independent provenance cannot be established the API must report an
      unverified/empirical status rather than a nominal one;
  R6  guarantee metadata stays consistent between backend, serialized response and
      frontend, and strict JSON serialization plus backward-compatible keys hold.

Everything asserted here is read from a real predictor or a real serialized HTTP
response. No model or evaluation artifact is read for writing, regenerated or replaced.
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml import conformal_predictor as cp_module
from app.ml import group_conformal as gc_module
from app.ml.conformal_predictor import (
    EXPOSURE_MODEL_SELECTION,
    EXPOSURE_NONE,
    EXPOSURE_UNKNOWN,
    GUARANTEE_EMPIRICAL,
    GUARANTEE_EXPLICIT_UNCERTIFIED,
    GUARANTEE_HEURISTIC,
    GUARANTEE_NOMINAL,
    GUARANTEE_UNAVAILABLE,
    GUARANTEE_UNVERIFIED,
    METHOD_NAME,
    CalibrationProvenance,
    ConformalPredictor,
    default_calibration_provenance,
)
from app.ml.group_conformal import GroupConformalPredictor

ENDPOINT = "/api/v1/predictions/conformal-interval"

BACKEND_APP_DIR = Path(cp_module.__file__).resolve().parents[1]
FRONTEND_TYPES = (
    Path(cp_module.__file__).resolve().parents[3] / "frontend" / "src" / "types" / "api.ts"
)

#: Keys the response has advertised since U8.2; consumers depend on them.
BACKWARD_COMPATIBLE_KEYS = (
    "predicted_demand_m3",
    "lower_bound_m3",
    "upper_bound_m3",
    "interval_width_m3",
    "confidence_level",
    "coverage_type",
    "group_conditional_guarantee",
    "calibration_source",
    "calibration_sample_size",
    "calibration_partition",
    "provenance_source",
    "threshold_units",
    "interval_construction",
    "required_calibration_size",
    "area_scale_factor",
    "fallback_reason",
    "status",
    "guarantee_status",
    "method",
    "interpretation",
)


# ─── R3/R4/R5: caller-supplied calibration arrays ────────────────────────────


def test_caller_supplied_arrays_are_not_automatically_nominal():
    """Supplying an array is not proof of an independent calibration split."""
    supplied = ConformalPredictor(use_normalized=True, calibration_sample_size=450)

    assert supplied.provenance_source == "explicit"
    assert supplied.calibration_declared_independent is False
    assert supplied.calibration_selection_exposure == EXPOSURE_UNKNOWN
    assert supplied.guarantee_status() == GUARANTEE_EXPLICIT_UNCERTIFIED
    assert supplied.guarantee_status() != GUARANTEE_NOMINAL


def test_uncertified_caller_arrays_do_not_assert_a_guarantee():
    supplied = ConformalPredictor(use_normalized=True, calibration_sample_size=450)
    interval = supplied.predict_interval(100.0, farm_area_ha=1.0)

    assert interval["guarantee_status"] == GUARANTEE_EXPLICIT_UNCERTIFIED
    interpretation = interval["interpretation"]
    assert "not established" in interpretation
    assert "guaranteed" not in interpretation.split("rather than")[0]
    # An interval still exists; it is just not certified.
    assert interval["coverage_type"] == "marginal"
    assert interval["lower_bound_m3"] <= 100.0 <= interval["upper_bound_m3"]


def test_nominal_label_requires_an_explicit_opt_in():
    undeclared = ConformalPredictor(use_normalized=True, calibration_sample_size=450)
    declared = ConformalPredictor(
        use_normalized=True,
        calibration_sample_size=450,
        declare_independent_calibration=True,
    )

    assert undeclared.guarantee_status() == GUARANTEE_EXPLICIT_UNCERTIFIED
    assert declared.guarantee_status() == GUARANTEE_NOMINAL
    assert declared.calibration_selection_exposure == EXPOSURE_NONE


def test_artifact_backed_calibration_is_never_nominal():
    """The artifact's calibration split also performed early stopping."""
    for predictor in (ConformalPredictor(), ConformalPredictor(use_normalized=True)):
        assert predictor.provenance_source == "artifact"
        assert predictor.calibration_selection_exposure == EXPOSURE_MODEL_SELECTION
        assert predictor.guarantee_status() != GUARANTEE_NOMINAL


def test_unknown_provenance_reports_unverified():
    prov = CalibrationProvenance(
        q_hat_m3=None, q_norm_m3=None, sample_size=None, source="fallback_default"
    )
    predictor = ConformalPredictor(provenance=prov)

    assert predictor.guarantee_status() == GUARANTEE_UNVERIFIED
    assert predictor.calibration_selection_exposure == EXPOSURE_UNKNOWN


def test_group_conformal_also_requires_declared_independence():
    undeclared = GroupConformalPredictor(min_group_size=5)
    undeclared.calibrate([10.0] * 20, [1.0] * 20, ["a"] * 20)
    iv = undeclared.predict_interval(100.0, group="a")

    assert iv["guarantee_status"] == GUARANTEE_EXPLICIT_UNCERTIFIED
    assert iv["calibration_selection_exposure"] == EXPOSURE_UNKNOWN


# ─── R6: consistency between code, serialized response and frontend types ────


def test_every_guarantee_constant_is_declared_in_the_frontend_type():
    """The frontend union must not silently drop a status the backend can emit."""
    source = FRONTEND_TYPES.read_text(encoding="utf-8")
    constants = {
        value
        for name, value in vars(cp_module).items()
        if name.startswith("GUARANTEE_") and isinstance(value, str)
    }

    assert constants, "no guarantee constants found"
    missing = sorted(c for c in constants if f"'{c}'" not in source)
    assert missing == [], f"frontend ConformalGuaranteeStatus missing: {missing}"


def test_method_name_describes_construction_not_a_guarantee():
    for text in (METHOD_NAME, gc_module.GLOBAL_METHOD, gc_module.GROUP_METHOD):
        lowered = text.lower()
        assert "guarantee" not in lowered
        assert "distribution-free" not in lowered
        assert "finite-sample" not in lowered


def test_route_description_does_not_claim_a_guarantee():
    from app.api import agronomy_routes

    # The description is an implicit multi-line concatenation, so normalize it first.
    source = " ".join(inspect.getsource(agronomy_routes).replace('"', " ").split())
    # The description may use the phrase only to *deny* it.
    assert "No distribution-free finite-sample guarantee is claimed" in source


def test_group_conformal_stays_isolated_from_the_production_path():
    """The group component is research-only: no production module imports it."""
    importers = []
    for path in BACKEND_APP_DIR.rglob("*.py"):
        if path.name == "group_conformal.py":
            continue
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if stripped.startswith(("import ", "from ")) and "group_conformal" in stripped:
                importers.append(f"{path.name}: {stripped}")
                break

    assert importers == [], f"group conformal is imported by: {importers}"


# ─── R6: serialized responses ────────────────────────────────────────────────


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


def test_serialized_response_keeps_every_advertised_key(client, token):
    data = _post(client, token).json()

    missing = [key for key in BACKWARD_COMPATIBLE_KEYS if key not in data]
    assert missing == []


def test_serialized_response_is_strict_json(client, token):
    res = _post(client, token)

    assert res.status_code == 200
    raw = res.text
    assert "Infinity" not in raw
    assert "NaN" not in raw
    parsed = json.loads(raw)  # must not raise
    assert parsed["guarantee_status"] == GUARANTEE_HEURISTIC


def test_serialized_unavailable_interval_nulls_bounds_and_source(client, token, monkeypatch):
    from app.ml.conformal_predictor import conformal_predictor as served

    monkeypatch.setattr(served, "calibration_sample_size", 4)

    data = _post(client, token).json()

    assert data["coverage_type"] == "unavailable"
    assert data["guarantee_status"] == GUARANTEE_UNAVAILABLE
    assert data["upper_bound_m3"] is None
    assert data["interval_width_m3"] is None
    assert data["calibration_source"] is None


def test_endpoint_rejects_unauthenticated_callers(client):
    res = client.post(
        ENDPOINT,
        json={"predicted_demand_m3": 120.0, "farm_area_ha": 2.0, "growth_stage": "flowering"},
        headers={"Authorization": ""},
    )

    assert res.status_code in (401, 403)
    assert res.status_code != 200


def test_endpoint_accepts_expert_and_guest_roles(client, token):
    from tests.auth_helpers import expert_headers

    expert = client.post(
        ENDPOINT,
        json={"predicted_demand_m3": 120.0, "farm_area_ha": 2.0, "growth_stage": "flowering"},
        headers=expert_headers(),
    )
    guest = _post(client, token)

    # RBAC is unchanged: both tiers that were allowed before remain allowed.
    assert expert.status_code == 200
    assert guest.status_code == 200


# ─── Recorded artifact facts (read-only pins) ────────────────────────────────


def test_served_calibration_matches_the_unchanged_artifact():
    prov = default_calibration_provenance()

    assert prov.source == "artifact"
    assert prov.q_hat_m3 == pytest.approx(45.68)
    assert prov.q_norm_m3 == pytest.approx(25.661)
    assert prov.sample_size == 450
    assert prov.partition == "val"
