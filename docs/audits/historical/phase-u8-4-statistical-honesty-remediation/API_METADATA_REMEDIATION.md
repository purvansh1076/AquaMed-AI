# API Metadata Remediation (F2)

**Defect:** a single response asserted a distribution-free finite-sample guarantee (`method`) while
stating that no such guarantee exists (`guarantee_status`).

---

## 1. Before / after on the wire

`POST /api/v1/predictions/conformal-interval` with `{"predicted_demand_m3": 75.0, "farm_area_ha": 1.2}`:

| Field | Before | After |
|:--|:--|:--|
| `method` | `"Split Conformal Prediction (Distribution-Free Finite-Sample Guarantee)"` | `"Split Conformal Prediction (Empirical Calibration; Area-Scaled Interval)"` |
| `guarantee_status` | `heuristic_area_scaled_no_finite_sample_guarantee` | `heuristic_area_scaled_no_finite_sample_guarantee` |
| `calibration_selection_exposure` | *(absent)* | `"val_split_used_for_model_selection"` |
| `calibration_source` (on unavailable) | `"global"` | `null` |
| `threshold_units` | `m3_absolute_residual` | unchanged |
| `required_calibration_size` | `9` | unchanged |
| `interpretation` | "heteroscedastic area-scaled threshold … area scaling sits outside the strict split-conformal guarantee" | unchanged in substance |

The contradiction is gone: `method` describes the *construction*, `guarantee_status` carries the only
statistical claim.

## 2. Guarantee vocabulary

`backend/app/ml/conformal_predictor.py`:

```python
GUARANTEE_NOMINAL    = "nominal_exchangeability_assumed"                  # explicit, caller-supplied arrays only
GUARANTEE_HEURISTIC  = "heuristic_area_scaled_no_finite_sample_guarantee"  # served path
GUARANTEE_EMPIRICAL  = "empirical_calibration_model_selection_exposed"     # artifact-backed, normalised
GUARANTEE_UNVERIFIED = "unverified"
GUARANTEE_UNAVAILABLE = "unavailable"
```

`nominal_exchangeability_assumed` is now reachable **only** when `provenance_source == "explicit"`, i.e.
when the caller passes its own calibration arrays to `GroupConformalPredictor.calibrate` or constructs
`ConformalPredictor(..., calibration_sample_size=...)`. The artifact-backed path can no longer be
labelled as if exchangeability had been established — that is the F1 requirement enforced in metadata.

## 3. Method strings (all three)

| Constant | Value |
|:--|:--|
| `conformal_predictor.METHOD_NAME` | `Split Conformal Prediction (Empirical Calibration; Area-Scaled Interval)` |
| `group_conformal.GROUP_METHOD` | `Group-Conditional Split Conformal Prediction (Area-Normalized Residual)` |
| `group_conformal.GLOBAL_METHOD` | aliased to `METHOD_NAME` (single source of truth; previously a duplicated, guarantee-claiming literal) |

None contains `Distribution-Free`, `distribution-free`, or `Finite-Sample Guarantee`. Enforced by
`test_method_names_do_not_assert_a_guarantee`.

## 4. Key and backward compatibility

No key was removed or renamed. `method`, `guarantee_status`, `calibration_source`, `threshold_units`,
`interval_construction`, `required_calibration_size`, `coverage_type`, `group_conditional_guarantee`,
`fallback_reason`, `status`, `interpretation` all keep their names and types.

Additions only:

- `calibration_selection_exposure` (string) — one of `val_split_used_for_model_selection`,
  `none_declared`, `unknown`.
- one new *enum value* for `guarantee_status`: `empirical_calibration_model_selection_exposed`.

The new enum value is a wire-visible change, documented here and in `frontend/src/types/api.ts`. Clients
that switch exhaustively on `guarantee_status` must add a branch; clients that only display it are
unaffected. The served path's value did **not** change (`heuristic_area_scaled_no_finite_sample_guarantee`),
so existing consumers of the production interval see identical status.

Semantics that changed, both corrections:

| Change | Impact |
|:--|:--|
| `calibration_source` is `null` when `coverage_type == "unavailable"` | no interval exists, so naming a source was misleading. `coverage_type` / `status` already signal unavailability |
| normalised artifact path may return `empirical_…` instead of `nominal_…` | affects the research/group path only; it is not wired into production |

## 5. Strict JSON preserved

Unavailable intervals still serialize as `upper_bound_m3: null`, `interval_width_m3: null`,
`lower_bound_m3: 0.0`, with no `Infinity`/`NaN` tokens. Asserted on the raw response body in
`test_serialized_unavailable_interval_reports_null_calibration_source` and in the pre-existing
`test_conformal_api_*_serialization` cases.

## 6. Tests that inspect the response, not the constants

| Test | What it proves |
|:--|:--|
| `test_serialized_response_method_agrees_with_guarantee_status` | parses the real HTTP body: no guarantee marker in `method`, status is heuristic, exposure present |
| `test_serialized_response_carries_selection_exposure` | the served response declares artifact-backed exposure |
| `test_serialized_unavailable_interval_reports_null_calibration_source` | `calibration_source is None`, `upper_bound_m3 is None`, strict JSON |
| `test_served_predictor_never_claims_a_guarantee` | unit level, on the real predictor |
| `test_interpretation_matches_guarantee_status_for_every_state` | wording cannot say "guaranteed" where status denies it |

## 7. Documentation aligned

- `backend/app/api/agronomy_routes.py` endpoint description no longer says "mathematically guaranteed".
- `docs/AQUAMEDI_AI_MODEL_CARD.md` §6 replaced the `P(Y ∈ C(X)) ≥ 0.90` claim with the empirical status
  and the recomputed-vs-recorded threshold explanation.
- `docs/AQUAMEDI_AI_MODEL_CARD.md` §2.1 no longer advertises "distribution-free" conformal quantification.

Historical narrative documents that still make the old claim were **not** rewritten in this phase; they
are enumerated in `REMAINING_LIMITATIONS.md`.
