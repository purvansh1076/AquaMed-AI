"""
AquaMedi AI — Conformal Prediction API & RFC 8259 JSON Serialization Verification.

Exercises the live FastAPI route ``/api/v1/predictions/conformal-interval`` end to
end (real router, real request validation, real JWT auth, real predictor logic):

  - Valid artifact-backed global calibration
  - Group/crop_type metadata pass-through
  - Missing crop_type
  - Insufficient calibration (k > n) — real CP-01 branch, not a mock
  - Invalid / non-finite calibration threshold
  - Unknown calibration sample size
  - Strict RFC 8259 serialization (no unquoted Infinity/NaN; null bounds)
  - Unauthenticated access is rejected

Phase U8.2 replaced the previously mocked insufficient-calibration case with a
monkeypatched *calibration parameter* on the real singleton, so the code under
test is the production predictor rather than a hand-written dictionary.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml.conformal_predictor import conformal_predictor

ENDPOINT = "/api/v1/predictions/conformal-interval"


@pytest.fixture(scope="module")
def client():
    from tests.auth_helpers import guest_headers

    return TestClient(app, headers=guest_headers())


@pytest.fixture(scope="module")
def unauthed_client():
    return TestClient(app)


@pytest.fixture(scope="module")
def farmer_client_token(client):
    res = client.post("/api/v1/auth/guest-session")
    assert res.status_code == 200
    return res.json()["access_token"]


def _assert_strict_json(res) -> None:
    """Raw body must be RFC 8259 compliant: no unquoted Infinity/NaN tokens."""
    assert res.headers["content-type"].startswith("application/json")
    raw = res.text
    assert "Infinity" not in raw
    assert "-Infinity" not in raw
    assert "NaN" not in raw


def _assert_null_bounds(res) -> None:
    _assert_strict_json(res)
    data = res.json()
    assert data["upper_bound_m3"] is None
    assert data["interval_width_m3"] is None
    assert data["lower_bound_m3"] == 0.0


# ─── Valid calibration ────────────────────────────────────────────────────────


def test_conformal_api_normal_success(client, farmer_client_token):
    headers = {"Authorization": f"Bearer {farmer_client_token}"}
    payload = {
        "predicted_demand_m3": 75.0,
        "farm_area_ha": 1.2,
        "growth_stage": "vegetative",
        "crop_type": "sugarcane",
    }
    res = client.post(ENDPOINT, json=payload, headers=headers)

    assert res.status_code == 200
    _assert_strict_json(res)
    data = res.json()

    assert data["predicted_demand_m3"] == 75.0
    assert data["lower_bound_m3"] < 75.0 < data["upper_bound_m3"]
    assert data["interval_width_m3"] > 0
    assert data["crop_type"] == "sugarcane"
    assert data["coverage_type"] == "marginal"
    assert data["group_conditional_guarantee"] is False
    assert data["calibration_source"] == "global"
    assert data["status"] == "SUCCESS"
    # Artifact-derived provenance is surfaced on the wire.
    assert data["calibration_sample_size"] == 450
    assert data["calibration_partition"] == "val"
    assert data["threshold_units"] == "m3_absolute_residual"
    assert data["required_calibration_size"] == 9
    assert data["provenance_source"] == "artifact"
    # Area scaling applied once => half width == q_hat * s(A).
    assert data["upper_bound_m3"] - 75.0 == pytest.approx(
        45.68 * (0.8 + 0.2 * 1.2), abs=0.02
    )


def test_conformal_api_missing_crop_type(client, farmer_client_token):
    headers = {"Authorization": f"Bearer {farmer_client_token}"}
    payload = {"predicted_demand_m3": 50.0, "farm_area_ha": 1.0, "growth_stage": "flowering"}
    res = client.post(ENDPOINT, json=payload, headers=headers)

    assert res.status_code == 200
    data = res.json()
    assert data["crop_type"] is None
    assert data["status"] == "SUCCESS"
    assert data["is_critical_stage"] is True


# ─── Insufficient / invalid calibration (real CP-01 branch) ──────────────────


def test_conformal_api_insufficient_calibration_serialization(
    client, farmer_client_token, monkeypatch
):
    """Real CP-01 path: n=4 < required=9 must serialize as null bounds."""
    headers = {"Authorization": f"Bearer {farmer_client_token}"}
    monkeypatch.setattr(conformal_predictor, "calibration_sample_size", 4)

    res = client.post(
        ENDPOINT,
        json={
            "predicted_demand_m3": 100.0,
            "farm_area_ha": 1.0,
            "growth_stage": "vegetative",
            "crop_type": "cotton",
        },
        headers=headers,
    )

    assert res.status_code == 200
    _assert_null_bounds(res)
    data = res.json()
    assert data["status"] == "INSUFFICIENT_CALIBRATION_DATA"
    assert data["coverage_type"] == "unavailable"
    assert data["guarantee_status"] == "unavailable"
    assert data["group_conditional_guarantee"] is False
    assert data["fallback_reason"] == "INSUFFICIENT_CALIBRATION_DATA"
    assert data["calibration_sample_size"] == 4
    assert data["required_calibration_size"] == 9


@pytest.mark.parametrize("bad_threshold", [float("inf"), float("nan")])
def test_conformal_api_non_finite_threshold_serialization(
    client, farmer_client_token, monkeypatch, bad_threshold
):
    headers = {"Authorization": f"Bearer {farmer_client_token}"}
    monkeypatch.setattr(conformal_predictor, "q_hat", bad_threshold)

    res = client.post(
        ENDPOINT,
        json={"predicted_demand_m3": 100.0, "farm_area_ha": 1.0},
        headers=headers,
    )

    assert res.status_code == 200
    _assert_null_bounds(res)
    data = res.json()
    assert data["status"] == "INSUFFICIENT_CALIBRATION_DATA"
    assert data["fallback_reason"] == "INVALID_CALIBRATION_THRESHOLD"
    assert data["guarantee_status"] == "unavailable"


def test_conformal_api_unknown_calibration_size_is_unverified_not_unavailable(
    client, farmer_client_token, monkeypatch
):
    """Unknown provenance must keep usable bounds but claim no guarantee (D1)."""
    headers = {"Authorization": f"Bearer {farmer_client_token}"}
    monkeypatch.setattr(conformal_predictor, "calibration_sample_size", None)

    res = client.post(
        ENDPOINT,
        json={"predicted_demand_m3": 100.0, "farm_area_ha": 1.0},
        headers=headers,
    )

    assert res.status_code == 200
    _assert_strict_json(res)
    data = res.json()
    assert data["status"] == "SUCCESS"
    assert data["guarantee_status"] == "unverified"
    assert data["calibration_sample_size"] is None
    assert data["lower_bound_m3"] <= 100.0 <= data["upper_bound_m3"]


# ─── Validation and auth boundaries ──────────────────────────────────────────


def test_conformal_api_rejects_negative_demand(client, farmer_client_token):
    headers = {"Authorization": f"Bearer {farmer_client_token}"}
    res = client.post(
        ENDPOINT, json={"predicted_demand_m3": -1.0, "farm_area_ha": 1.0}, headers=headers
    )

    assert res.status_code == 422


def test_conformal_api_unauthorized_access(unauthed_client):
    res = unauthed_client.post(
        ENDPOINT, json={"predicted_demand_m3": 50.0, "farm_area_ha": 1.0}
    )

    assert res.status_code in (401, 403)
