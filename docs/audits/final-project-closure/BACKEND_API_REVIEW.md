# Backend and API Review

**Scope:** FastAPI routes, Pydantic schemas, services and inference components touched or affected by U8.2–U8.5.

---

## 1. Conformal surface

### Routes

| Route | Auth | Behaviour |
|---|---|---|
| `POST /api/v1/predictions/conformal-interval` | `require_farmer_or_expert` | Uses the process-wide artifact-backed predictor; area-scaled absolute threshold |
| `POST /api/v1/predictions/predict` (and batch) | `require_farmer_or_expert` | Embeds `conformal_interval` from the same predictor instance |

Route description text: *"Produces an empirical 90% target prediction interval around predicted demand
(area-scaled absolute-residual calibration). No distribution-free finite-sample guarantee is claimed; see
guarantee_status in the response."* This matches the code.

### Response keys

`predicted_demand_m3`, `point_prediction_m3`, `lower_bound_m3`, `upper_bound_m3`, `interval_width_m3`,
`confidence_level`, `is_critical_stage`, `crop_type`, `coverage_type`, `group_conditional_guarantee`,
`calibration_source`, `calibration_sample_size`, `calibration_partition`, `provenance_source`,
`calibration_selection_exposure`, `threshold_units`, `interval_construction`, `required_calibration_size`,
`area_scale_factor`, `fallback_reason`, `status`, `guarantee_status`, `method`, `interpretation`.

U8.3–U8.5 changes were additive (`calibration_selection_exposure`, `threshold_units`, `interval_construction`,
`provenance_source`, `required_calibration_size`, `area_scale_factor`) or value-only. No key was removed or
renamed, so existing consumers keep working.

### Serialization

* Unavailable intervals use `float("inf")` internally and serialize as JSON `null`; Pydantic/FastAPI never emits
  `Infinity` or `NaN` tokens.
* `test_conformal_api_serialization.py` (8 tests) exercises the serialized JSON directly and asserts `null`, not
  `inf`/`NaN`, for both the insufficient-sample and invalid-threshold branches.
* `test_conformal_calibration_provenance.py` (85 tests) covers artifact loading, fallback, malformed blocks,
  sample-size validation and the exact-vs-stored threshold relationship.

### Fallbacks

| Condition | `status` | `coverage_type` | `calibration_source` | `guarantee_status` |
|---|---|---|---|---|
| Artifact missing/malformed | `SUCCESS` (but `n=None`) | `marginal` | `global` | `unverified` |
| `n < 9` | `INSUFFICIENT_CALIBRATION_DATA` | `unavailable` | `null` | `unavailable` |
| Threshold non-finite/≤0 | `INSUFFICIENT_CALIBRATION_DATA` | `unavailable` | `null` | `unavailable` |
| Normal group path, no calibration run | `SUCCESS` | `marginal_fallback` | `artifact_default` | `unverified` |

The fallback default keeps the documented threshold but reports `unverified` because the calibration size cannot
be established — it does not silently reuse `n = 450`.

---

## 2. Group-conditional component

`backend/app/ml/group_conformal.py` is a research/validation component and is **not** imported by the production
prediction path (only by tests and its own module). It emits the same provenance keys plus `group`,
`group_conditional_guarantee`, `fallback_reason`. `calibrate()` requires explicit arrays and accepts
`declare_independent_calibration=False` by default; without the flag it reports
`empirical_calibration_provenance_unverified`. Its `min_group_size = 30` is documented as a practical heuristic,
not a conditional-coverage proof.

---

## 3. Units and area scaling

`s(A) = 0.8 + 0.2·clamp(A, 0.5, 5.0)` is computed once per call and reported as `area_scale_factor`. Bounds are in
m³, rounded to 2 decimals, with the lower bound floored at 0. The scale is applied to the threshold, never to the
point prediction, and `threshold_units` states whether the underlying score was absolute or normalised.

Physical interpretation caveat retained in `AQUAMEDI_AI_MODEL_CARD.md`: the model predicts net plant absorption;
canal gate delivery must divide by field application efficiency (≈0.70).

---

## 4. Side-effect review of U8.2–U8.5

| Change | Risk | Verdict |
|---|---|---|
| New `guarantee_status` values | Enum drift between backend and TS | Checked: unions identical |
| `declare_independent_calibration` parameter | Callers accidentally asserting independence | Default `False` everywhere; not exposed over HTTP |
| `calibration_selection_exposure` | Breaking consumers | Additive only |
| `AgronomyRoutes` conformal docstring | None | Text only |
| `predictor.py` imports the singleton lazily | Circular import | Import is inside the method, unchanged pattern |
| Removed "distribution-free guarantee" method name | Consumers parsing `method` string | `method` is descriptive metadata; frontend does not parse it |

No unrelated route, schema, service or optimizer was modified.

---

## 5. Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| B-01 | — | Served status (`heuristic_…`) matches route description, model card and frontend | Verified |
| B-02 | — | No `NaN`/`Infinity` reaches JSON | Verified by 8 serialization tests |
| B-03 | — | Unavailable state never claims a calibration source | Verified |
| B-04 | Info | `identity` dependency is bound but unused in some read-only routes | Pre-existing, harmless; left unchanged to avoid unrelated churn |
| B-05 | Info | `settings.secret_key = "CHANGE_ME_IN_PRODUCTION"` is unused; JWT uses the required `jwt_secret_key` | Dead config; documented, not removed (env-compat) |

No backend defect requiring correction was found in this review. Backend suite: 1008 passed, exit 0.
