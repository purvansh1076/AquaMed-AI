# AquaMedi AI — Group Conformal Audit (U8.3)

**Document ID:** `GROUP_CONFORMAL_AUDIT.md`
**Scope:** `backend/app/ml/group_conformal.py` and its isolation from production.

---

## 1. Implementation Checks

| Requirement | Verdict | Evidence |
| :--- | :---: | :--- |
| Exact finite-sample order statistic | ✅ | `_compute_conformal_quantile` returns `sorted[k-1]`; delegates the index to the shared `finite_sample_order_statistic_index` (no duplicated formula) |
| `k > n` refusal | ✅ | returns `(inf, n, None)`; `predict_interval` then reports `unavailable` |
| Small-group behaviour | ✅ | `n_g < min_group_size` → global fallback, `fallback_reason = INSUFFICIENT_GROUP_SAMPLE_SIZE` |
| Empty-group behaviour | ✅ | empty arrays → `n = 0`, `inf` threshold, `INSUFFICIENT_CALIBRATION_DATA`; verified by `test_insufficient_calibration_data_predict_interval` and `test_order_statistic_all_non_finite_is_unavailable` |
| Unknown-group behaviour | ✅ | `fallback_reason = UNKNOWN_GROUP`, global quantile |
| No group specified | ✅ | `fallback_reason = NO_GROUP_SPECIFIED` |
| Length mismatch handling | ✅ (new) | raises `ValueError` instead of silent broadcasting |
| Non-finite input filtering | ✅ | `np.isfinite` mask before counting `n` |
| Group metadata | ✅ | `group`, `coverage_type ∈ {group_specific, marginal_fallback, unavailable}`, `calibration_source`, `calibration_sample_size`, `calibration_partition`, `provenance_source`, `guarantee_status` |
| Global provenance | ✅ | `global_n` / `global_q` derived from the artifact loader, not hard-coded 450/25.6610 |
| No false conditional-coverage claim | ✅ | `group_conditional_guarantee` documented as "calibrated on the group's own scores"; interpretation states the exchangeability + representativeness requirement |

`min_group_size` is correctly **not** presented as a theoretical guarantee; the docstring
calls it "a practical heuristic".

---

## 2. Unit Basis

The group predictor calibrates on `|r|/s(A)` and reconstructs with `·s(A)`. Every returned
payload declares `threshold_units = "m3_area_normalized_residual"` and
`interval_construction = "normalized_residual_x_area_scale"`. This is the statistically
coherent normalized construction, and it is explicitly *not* interchangeable with the
served physical threshold.

---

## 3. Production Isolation

```
grep -rn "group_conformal" app --include=*.py | grep -v "app/ml/group_conformal.py"
→ (no results)
```

No module under `app/` imports `GroupConformalPredictor` or `group_conformal_predictor`.
The singleton is constructed at import but never consumed outside tests. **Isolation
confirmed.**

Residual risk (correctly documented by U8.2): if the singleton were wired into
`predictor.py` without a unit decision, it would serve `25.661·s(A)` instead of
`45.68·s(A)` — a ~44% narrower interval reported as "90%" — and it would claim
`nominal_exchangeability_assumed` on a calibration set contaminated by early stopping.
The isolation is the only safeguard; there is no runtime guard that would refuse the
combination.

---

## 4. Defects Found (minor)

| # | Defect | Impact |
| :--- | :--- | :--- |
| G1 | `self._base` is assigned in `__init__` and again in `calibrate`, and never read anywhere | Dead state; misleading (suggests delegation that does not happen) |
| G2 | `import math` is unused after delegating to `finite_sample_order_statistic_index` | Dead import |
| G3 | An *uncalibrated* instance still returns `status: SUCCESS` (with `guarantee_status: unverified` and `calibration_source: artifact_default`) rather than an explicit "calibration not run" status | Acceptable, but a consumer checking only `status` sees success |
| G4 | `_finite_sample_quantile_level` exists only for tests | Acceptable (public research helper) |

None of these affect the served path, because nothing in production uses this module.

---

## 5. Group Verdict

The group predictor is mathematically correct, honest about its limits, and correctly
isolated. It carries only minor dead code. It should not be wired into production until a
deliberate decision is made about (a) the unit basis and (b) obtaining a calibration set
free of early-stopping selection.
