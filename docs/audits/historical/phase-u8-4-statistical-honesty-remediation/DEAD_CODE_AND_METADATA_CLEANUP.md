# Dead Code and Metadata Cleanup (F5)

**Rule applied:** verify references, imports, initialisation paths, dynamic access and runtime call sites
before deleting. Nothing was deleted on the strength of "looks unused".

---

## 1. `_load_q_hat_from_artifacts()` — deleted

Verification performed:

| Check | Result |
|:--|:--|
| `grep -rn "_load_q_hat_from_artifacts"` across `backend/` | one definition in `conformal_predictor.py`; **zero** call sites in `app/` or `tests/` |
| Dynamic access (`getattr`, `importlib`, string lookup) | none |
| Module `__all__` | absent, so no declared export |
| Singleton construction | `conformal_predictor = ConformalPredictor()` — does **not** call the loader; the threshold comes from `default_calibration_provenance()` inside `__init__` |

The helper duplicated what `default_calibration_provenance()` already provides and had been retained in
U8.2 as a "compatible shim" with no consumer. It was removed, and
`test_legacy_threshold_loader_is_gone` asserts `not hasattr(cp_module, "_load_q_hat_from_artifacts")`.

No public API changed: the module's public surface is `ConformalPredictor`, the `GUARANTEE_*` /
`STATUS_*` / `THRESHOLD_UNITS_*` / `CONSTRUCTION_*` constants, `CalibrationProvenance`,
`load_calibration_provenance`, `default_calibration_provenance`, `minimum_calibration_size`,
`finite_sample_order_statistic_index`, and the `conformal_predictor` singleton.

## 2. `GroupConformalPredictor._base` — deleted

Verification performed:

| Check | Result |
|:--|:--|
| Assignment sites | `__init__` and `calibrate()` |
| Read sites | **none** — `grep "_base"` over `app/` returns only those two assignments (the other hit is `shap_expl.base_value`, unrelated) |
| Behavioural dependence | `_resolve()` and `predict_interval()` read `self.group_q`, `self.global_q`, `self.group_n`, `self.global_n` — never `_base` |

It was dead state that implied delegation to `ConformalPredictor` which never happened. Both assignments
were removed, together with the now-unused `ConformalPredictor` import. `test_group_predictor_has_no_unused_base_predictor`
asserts `not hasattr(gcp, "_base")` and that the import is gone.

## 3. `import math` in `group_conformal.py` — deleted

After the `_base` removal, `math` has no remaining use in the module: the order-statistic arithmetic lives
in `finite_sample_order_statistic_index` (imported from `conformal_predictor`), and `math.isinf` is never
called. Verified with a grep for `math.` (zero hits) and by the module importing successfully.
`np.isfinite` is used instead, and `numpy` remains imported.

## 4. Unavailable-interval metadata corrected

An interval that does not exist must not name a calibration source.

| Location | Before | After |
|:--|:--|:--|
| `ConformalPredictor.predict_interval` → insufficient-calibration branch | `"calibration_source": "global"` | `"calibration_source": None` |
| `ConformalPredictor.predict_interval` → invalid-threshold branch | already `None` | unchanged |
| `GroupConformalPredictor.predict_interval` → unavailable branch | inherited `"global"` / `"group"` from `_resolve()` | explicitly set to `None` |

The successful branches are unchanged (`"global"`, `"group"`, `"artifact_default"`), so every existing
consumer of a *real* interval sees identical values. `status == "INSUFFICIENT_CALIBRATION_DATA"` and
`coverage_type == "unavailable"` already carried the signal; the source field no longer contradicts them.

Tests: `test_unavailable_global_interval_reports_no_calibration_source`,
`test_unavailable_group_interval_reports_no_calibration_source`,
`test_serialized_unavailable_interval_reports_null_calibration_source`.

## 5. Duplicate method literal removed

`GLOBAL_METHOD` repeated `METHOD_NAME`'s string verbatim in a second module, so the two could drift.
It is now `GLOBAL_METHOD = METHOD_NAME` with `METHOD_NAME` imported once. Any future edit to the method
string changes both paths simultaneously.

## 6. Isolation and unit boundaries preserved

Not touched in this phase, and re-verified:

| Property | Status |
|:--|:--|
| `group_conformal` has no production importer outside itself and its tests | unchanged (grep over `app/`) |
| Group predictor calibrates on `|r| / s(A)` and reconstructs with `q · s(A)` | unchanged |
| Served predictor uses absolute residuals with `use_normalized=False` | unchanged |
| Both thresholds remain m³-valued after the single area multiplication | unchanged (`test_area_scale_is_applied_exactly_once`) |
| `group_conditional_guarantee` is `False` on every marginal/fallback path | unchanged |

## 7. Files and net effect

| File | Change |
|:--|:--|
| `backend/app/ml/conformal_predictor.py` | −6 lines dead helper, +exposure field/constant, +null calibration source |
| `backend/app/ml/group_conformal.py` | −17 lines dead state + 1 import, +empirical status branch, +null calibration source |
| `backend/tests/test_statistical_honesty_u8_4.py` | new guards for all of the above |

No behaviour change for any successful prediction; only unavailable-state metadata and statistical
labelling changed.
