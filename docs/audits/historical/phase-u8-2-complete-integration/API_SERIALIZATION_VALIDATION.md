# AquaMedi AI — API Serialization Validation (U8.2)

**Document ID:** `API_SERIALIZATION_VALIDATION.md`
**Endpoint:** `POST /api/v1/predictions/conformal-interval`
**Date:** November 28, 2026

---

## 1. Endpoint Under Test

| Property | Value |
| :--- | :--- |
| Route | `backend/app/api/agronomy_routes.py::compute_conformal_interval` |
| Mount | `app.include_router(agronomy_router, prefix="/api/v1")` (`main.py:140`) |
| Auth | `Depends(require_farmer_or_expert)` — real JWT, no bypass |
| Request model | `ConformalIntervalRequest` (`predicted_demand_m3` ≥ 0, `farm_area_ha` ∈ [0.05, 100], `growth_stage`, `crop_type`) |
| Return annotation | `-> Dict[str, Any]` — **load-bearing**, see §4 |

Authentication in tests uses `tests/auth_helpers.guest_headers()`, which mints a signed
token with the application's own `create_access_token` and the configured test secret.
No `dependency_overrides` exist anywhere in the suite.

---

## 2. Tests (8, all against the real app and real predictor)

| Test | Path exercised |
| :--- | :--- |
| `test_conformal_api_normal_success` | Real predictor, artifact-backed `n=450`, full metadata on the wire |
| `test_conformal_api_missing_crop_type` | Real predictor, `crop_type` absent → `null` |
| `test_conformal_api_insufficient_calibration_serialization` | Real CP-01 branch (`n` patched to 4) → null bounds |
| `test_conformal_api_non_finite_threshold_serialization[inf]` | Real branch, `q_hat = inf` |
| `test_conformal_api_non_finite_threshold_serialization[nan]` | Real branch, `q_hat = nan` |
| `test_conformal_api_unknown_calibration_size_is_unverified_not_unavailable` | Real branch, `n = None` → finite bounds + `unverified` |
| `test_conformal_api_rejects_negative_demand` | Pydantic validation → 422 |
| `test_conformal_api_unauthorized_access` | Unauthenticated client → 401/403 |

**Change from the pre-existing suite:** the previous insufficient-calibration test
replaced `predict_interval` with a hand-written dictionary. It verified only that a
pre-built payload could be serialized. U8.2 patches a single **calibration parameter**
on the real singleton instead, so the production decision logic runs and the production
branch is what reaches the wire. The mock is gone entirely.

---

## 3. Observed Behaviour

| Case | Status | `upper_bound_m3` | `interval_width_m3` | `status` | `fallback_reason` |
| :--- | ---: | :--- | :--- | :--- | :--- |
| Valid global (`n=450`) | 200 | finite | finite | `SUCCESS` | `null` |
| `n = 4 < 9` | 200 | `null` | `null` | `INSUFFICIENT_CALIBRATION_DATA` | `INSUFFICIENT_CALIBRATION_DATA` |
| `q_hat = inf` / `nan` | 200 | `null` | `null` | `INSUFFICIENT_CALIBRATION_DATA` | `INVALID_CALIBRATION_THRESHOLD` |
| `n = null` | 200 | finite | finite | `SUCCESS` | `null` (`guarantee_status: unverified`) |
| Negative demand | 422 | — | — | `validation_error` | — |
| No credentials | 401/403 | — | — | — | — |

Every case asserts `content-type: application/json` and that the raw body contains no
`Infinity`, `-Infinity` or `NaN` token.

Provenance on a valid response (verbatim from the live endpoint):

```
calibration_sample_size = 450
calibration_partition   = "val"
threshold_units         = "m3_absolute_residual"
required_calibration_size = 9
provenance_source       = "artifact"
guarantee_status        = "heuristic_area_scaled_no_finite_sample_guarantee"
area_scale_factor       = 1.04          (farm_area_ha = 1.2)
```
Half-width check: `75.0 → 122.53` equals `45.68 × 1.04 = 47.51`, confirming the area
scale is applied exactly once.

---

## 4. Why `inf` becomes `null` — and why that is fragile

Verified empirically with this project's interpreter (FastAPI 0.119.1 / Starlette 0.48.0 /
Pydantic 2.13.5) against a throwaway minimal app:

```
handler annotated  -> Dict[str, Any], returns inf
  200 {"lower_bound_m3":0.0,"upper_bound_m3":null,"interval_width_m3":null}
handler with NO return annotation, returns inf
  ValueError: Out of range float values are not JSON compliant: inf
jsonable_encoder({"u": inf})                     -> {'u': inf}      # no coercion
TypeAdapter(Dict[str, Any]).dump_python(mode="json") -> {'u': None} # coerced
```

Starlette's `JSONResponse` uses `json.dumps(..., allow_nan=False)`. The coercion to
`null` happens earlier, in FastAPI's response-field serialization, which routes a
hand-annotated return type through Pydantic JSON-mode dumping.

**Preserved invariant:** any future change that removes the `-> Dict[str, Any]` annotation,
returns a pre-built `JSONResponse`, or moves the payload into a Python-mode model will
turn the unavailable state into a **500** (the `@app.exception_handler(Exception)` in
`main.py:107` would produce `internal_error`, and `TestClient` would raise `ValueError`).
This is now recorded here and in the module docstring rather than left implicit.

---

## 5. Contract Additions

Additive only — no existing field was removed or retyped:

`calibration_partition`, `provenance_source`, `threshold_units`, `interval_construction`,
`required_calibration_size`, `area_scale_factor`, `guarantee_status`.

`PredictionResult.conformal_interval` is `Optional[Dict[str, Any]]`, so pipeline
consumers accept the extra keys unchanged.
