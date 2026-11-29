# AquaMedi AI — Security and Compatibility Review (U8.2)

**Document ID:** `SECURITY_AND_COMPATIBILITY_REVIEW.md`
**Date:** November 28, 2026

---

## 1. Authentication & Authorization

| Control | Status | Evidence |
| :--- | :--- | :--- |
| Conformal route requires a role | **Intact** | `identity: Dict[str, Any] = Depends(require_farmer_or_expert)` — unchanged |
| Weather route auth + bounds | **Intact** | `lat ∈ [-90, 90]`, `lon ∈ [-180, 180]`, `_identity: ... Depends(require_farmer_or_expert)` — Branch B hardening preserved verbatim |
| Unauthenticated access rejected | **Verified** | `test_conformal_api_unauthorized_access` → 401/403 against a client with no headers |
| Test auth is real, not a bypass | **Verified** | `tests/auth_helpers.guest_headers()` calls the application's own `create_access_token`; no `dependency_overrides` anywhere in `backend/tests` |
| Guest session flow | **Verified** | `test_conformal_api_normal_success` obtains a token from `POST /api/v1/auth/guest-session` |

No authentication or authorization code was modified in this phase.

## 2. Request Validation

* `ConformalIntervalRequest` unchanged in shape; `crop_type` is `Optional[str]`.
* Numeric bounds preserved: `predicted_demand_m3 >= 0`, `farm_area_ha ∈ [0.05, 100]`.
* Added assertion: `test_conformal_api_rejects_negative_demand` → **422**.
* `GroupConformalPredictor.calibrate` now rejects mismatched `residuals` / `scales` /
  `groups` lengths with `ValueError` instead of silently broadcasting.
* The conformal predictor rejects non-finite or non-positive thresholds before
  constructing an interval, so a corrupted artifact cannot emit a bogus interval.

## 3. Error Handling & Information Disclosure

* Non-finite bounds are converted to JSON `null` rather than leaking `Infinity`
  (invalid JSON) or crashing the request.
* The unavailable state returns **200 with an explicit status**, not a 500, and its
  interpretation text describes the condition, not internal state.
* `main.py`'s generic handler still shields stack traces (`internal_error`).
* No secrets, JWT contents, farmer identifiers or personal data are logged by the changed
  code. `load_calibration_provenance()` logs a threshold value and a sample count only,
  and logs the exception message on failure — no request data.
* No log statement was added to `predict_interval` or the route.

## 4. Secrets

* No secret was read, printed, or written.
* No `.env`, `.dev.vars` or credential file was touched.
* Tests continue to use the documented `conftest.py` test-only values.

## 5. Dependencies

* **No dependency was added, removed or upgraded.**
* Backend: `numpy` and `dataclasses` (stdlib) only; `dataclasses`/`math`/`json` were
  already imported in the module.
* Frontend: used only `react` and existing project utilities. No new package.
* `package.json` / `requirements*.txt` unmodified.

## 6. API Contract Compatibility

| Consumer | Impact |
| :--- | :--- |
| `app/ml/predictor.py::PredictionResult.conformal_interval` (`Optional[Dict[str, Any]]`) | Additive keys only — compatible |
| `app/services/scenario_service.py:116` (passes the dict through) | Compatible |
| `app/api/agronomy_routes.py` | Returns the dict directly — compatible |
| `frontend/src/types/api.ts` | Retyped to a named interface; strictly wider (all fields optional/nullable) |
| `frontend/src/pages/PredictionsPage.tsx` | Now delegates to `ConformalIntervalNote`; same DOM position and styles |

Field removals: **none**. Field renames: **none**. Retypes: `status: string` →
`ConformalStatus` union, `coverage_type: string` → union — both are *narrowing of a
previously untyped field to the exact values the backend already emits*, so no valid
payload is rejected.

Behavioral change to note: `crop_type` is now populated in pipeline-embedded
`conformal_interval` blocks (previously always `null`). This is an additive correction,
not a break.

## 7. Database

No schema, migration, query or ORM change. No database was contacted by any changed code
path or by any test in this phase.

## 8. Deployment / Operational

* No Docker, compose, migration or deployment command was run.
* No server was started.
* The response payload grew by 7 small metadata fields (≤ ~200 bytes), which does not
  affect any documented payload-size limit.

## 9. Residual Risks

| Risk | Severity | Mitigation |
| :--- | :--- | :--- |
| Removing the `-> Dict[str, Any]` annotation on the conformal route would turn the unavailable state into a 500 | Medium | Documented in the module docstring and `API_SERIALIZATION_VALIDATION.md` §4; covered indirectly by `test_conformal_api_non_finite_threshold_serialization` |
| A future `group_conformal_predictor` integration could mix unit bases | High | `threshold_units` / `interval_construction` are now in every payload; Option B isolation documented; no production importer exists |
| Artifact threshold is conservative but not exact | Low (safe direction) | Pinned test + documented in `CONFORMAL_STATISTICAL_VALIDATION.md` |
| Calibration count provenance is inferred from `dataset.n_val` rather than a dedicated field | Low | Validated loader; unknown ⇒ `unverified`, never a fabricated 450 |
