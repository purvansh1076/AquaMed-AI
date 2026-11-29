# API, Backend and Frontend Consistency

**Question:** do the route description, the serialized payload, the TypeScript types and the rendered
note all tell the same statistical story — and does anything overstate validity?

---

## 1. The single source of truth

`ConformalPredictor.guarantee_status()` decides the statistical claim. Everything else *describes*
that decision:

- the response field `guarantee_status`;
- the free-text `interpretation`, chosen by branch from the same status;
- the `method` string, which describes only the **construction** and is never a claim;
- the frontend note, which appends a caveat for every status in `GUARANTEE_FREE_STATUSES`.

This is why the two can no longer contradict each other: there is one branch point, and `method` was
removed from the claim surface in U8.4 (`METHOD_NAME` = "Split Conformal Prediction (Empirical
Calibration; Area-Scaled Interval)").

## 2. Route description

`POST /api/v1/predictions/conformal-interval` now declares:

> "Produces an empirical 90% target prediction interval around predicted demand (area-scaled
> absolute-residual calibration). No distribution-free finite-sample guarantee is claimed; see
> guarantee_status in the response."

Enforced by `test_route_description_does_not_claim_a_guarantee`, which normalises the multi-line
string before asserting the denial is present.

## 3. Response contract

Every successful response carries:

| Field | Example | Purpose |
|:--|:--|:--|
| `predicted_demand_m3`, `point_prediction_m3` | `221.38` | point estimate (two names kept for compatibility) |
| `lower_bound_m3`, `upper_bound_m3`, `interval_width_m3` | `152.86`, `289.90`, `137.04` | bounds |
| `confidence_level` | `0.9` | nominal level |
| `coverage_type` | `marginal` \| `marginal_fallback` \| `group_specific` \| `unavailable` | coverage basis |
| `group_conditional_guarantee` | `false` | never true on served paths |
| `calibration_source` | `global` \| `group` \| `artifact_default` \| `null` | provenance of the threshold |
| `calibration_sample_size` | `450` | `n` used for the quantile |
| `calibration_partition` | `val` | which split |
| `provenance_source` | `artifact` \| `explicit` \| `fallback_default` \| `unknown` | how the threshold arrived |
| `calibration_selection_exposure` | `val_split_used_for_model_selection` \| `none_declared` \| `unknown` | was the split used to select the model |
| `threshold_units` | `m3_absolute_residual` | unit basis |
| `interval_construction` | `absolute_residual_x_area_scale` | construction |
| `required_calibration_size` | `9` | minimum `n` for alpha = 0.10 |
| `area_scale_factor` | `1.5` | `s(A)` |
| `fallback_reason` | `null` \| code | why a fallback happened |
| `status` | `SUCCESS` \| `INSUFFICIENT_CALIBRATION_DATA` | request outcome |
| `guarantee_status` | see below | the statistical claim |
| `method` | construction description | never a claim |
| `interpretation` | prose | matches `guarantee_status` |

Backward compatibility is asserted by `test_serialized_response_keeps_every_advertised_key` against a
20-key list. All pre-existing keys remain; U8.4 and U8.5 only **added** fields.

## 4. Null and strict-JSON behaviour

Two states must not fabricate numbers:

| State | Bounds | `calibration_source` | `guarantee_status` |
|:--|:--|:--|:--|
| `n < required` | `lower = 0.0`, `upper = null`, `width = null` | `null` | `unavailable` |
| invalid threshold | `lower = 0.0`, `upper = null`, `width = null` | `null` | `unavailable` |

Internally the unavailable state uses `float("inf")`. The route is annotated `-> Dict[str, Any]`, and
FastAPI serialises non-finite floats as JSON `null`. Both facts are load-bearing:

- `test_serialized_response_is_strict_json` asserts `"Infinity"` and `"NaN"` never appear in the raw
  body and that `json.loads` succeeds;
- `test_serialized_unavailable_interval_nulls_bounds_and_source` asserts the nulls above on a real
  HTTP response.

An interval that does not exist must not name a calibration source — that was U8.3's F5 and remains
enforced.

## 5. Frontend wording

`frontend/src/components/predictions/ConformalIntervalNote.tsx`:

```ts
export const NO_GUARANTEE_SUFFIX =
  'Area-scaled and model-selection-exposed calibration; no distribution-free finite-sample guarantee is claimed.';

const GUARANTEE_FREE_STATUSES = new Set([
  'heuristic_area_scaled_no_finite_sample_guarantee',
  'empirical_calibration_model_selection_exposed',
  'empirical_calibration_provenance_unverified',   // added in U8.5
]);

export const COVERAGE_BASIS_TEXT = {
  group_specific: 'Group-specific calibration; coverage depends on within-group exchangeability.',
  marginal_fallback: 'Using pooled/global calibration; group-specific coverage is not established.',
  marginal: 'Nominal marginal coverage target under empirical calibration.',
};
```

Design points:

- The word "guaranteed" never appears in a rendered interval note.
- The 90% figure is always qualified by "Nominal marginal coverage target under empirical
  calibration."
- `isIntervalUnavailable()` treats `status === 'INSUFFICIENT_CALIBRATION_DATA'`, `guarantee_status ===
  'unavailable'`, `coverage_type === 'unavailable'`, a null/undefined upper bound, or a non-finite
  number as unavailable — so a JSON `null` can never be printed as a bound.
- `nominal_exchangeability_assumed` intentionally has **no** caveat suffix. It is the one label that
  asserts a claim, and it is now reachable only through an explicit caller attestation.

## 6. Type-level consistency

`frontend/src/types/api.ts` declares:

```ts
export type ConformalGuaranteeStatus =
  | 'nominal_exchangeability_assumed'
  | 'heuristic_area_scaled_no_finite_sample_guarantee'
  | 'empirical_calibration_model_selection_exposed'
  | 'empirical_calibration_provenance_unverified'
  | 'unverified'
  | 'unavailable';

export type ConformalSelectionExposure =
  | 'val_split_used_for_model_selection'
  | 'none_declared'
  | 'unknown';
```

`test_every_guarantee_constant_is_declared_in_the_frontend_type` reads `api.ts` and asserts that every
`GUARANTEE_*` string constant exported by the backend module appears in the frontend union. A future
backend status cannot be silently dropped by the UI.

## 7. Access control

Unchanged by this phase:

| Caller | Result |
|:--|:--|
| No `Authorization` header | rejected (`401`/`403`) |
| `farmer_guest` token | `200` |
| `expert` token | `200` |

Asserted by `test_endpoint_rejects_unauthenticated_callers` and
`test_endpoint_accepts_expert_and_guest_roles`. The dependency is still
`require_farmer_or_expert`; no role, permission or scope was widened or narrowed.

## 8. Group-conformal response

The research component now also emits `calibration_selection_exposure`, so the same metadata exists on
both predictors:

| State | Exposure |
|:--|:--|
| uncalibrated, artifact threshold | `val_split_used_for_model_selection` |
| calibrated, independence declared | `none_declared` |
| calibrated, independence not declared | `unknown` |

It remains unreachable from production routing (no production module imports it), which is asserted by
`test_group_conformal_stays_isolated_from_the_production_path`.

## 9. Not done

- No UI redesign. `PredictionsPage.tsx` changes are limited to the conformal note and its props.
- No change to guest/expert RBAC.
- No response key removed or renamed.
