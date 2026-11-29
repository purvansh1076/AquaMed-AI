# Complete Findings Register — Phase U8.5

Every finding raised by U8.3, U8.4 and this phase, with its final classification and evidence
pointer. Classifications are used exactly as defined by the mandate; a finding appears once, under its
strongest justified class.

**Classification legend**

| Class | Meaning |
|:--|:--|
| **F&T** | Fixed and tested |
| **F-NEV** | Fixed but not externally validated |
| **EMP** | Empirically supported (measurement, not proof) |
| **UNRES** | Unresolved due to missing historical evidence |
| **RETRAIN** | Requires future data collection or retraining |
| **OUT-AUTH** | Outside current authorization |

---

## A. Statistical validity

| ID | Finding | Class | Evidence / location |
|:--|:--|:--|:--|
| A-01 | The 450-record calibration split is the XGBoost early-stopping set, so calibration residuals are selection-contaminated | **EMP** | `best_iteration = 120` and `best_score = 29.5778` read from `xgb_model.joblib`; `trainer.train_xgboost` passes `eval_set=[(X_val, y_val)]` |
| A-02 | No finite-sample guarantee may be claimed for artifact-backed calibration | **F&T** | `GUARANTEE_EMPIRICAL` / `GUARANTEE_HEURISTIC`; `test_artifact_backed_calibration_is_never_nominal` |
| A-03 | A caller-supplied calibration array must not automatically qualify as `nominal_exchangeability_assumed` | **F&T** | New `GUARANTEE_EXPLICIT_UNCERTIFIED`; `test_caller_supplied_arrays_are_not_automatically_nominal` |
| A-04 | A supplied array is not proof of independent calibration; an explicit attestation is required | **F&T** | `declare_independent_calibration`; `test_nominal_label_requires_an_explicit_opt_in` |
| A-05 | Where independent provenance cannot be established, the API reports an unverified/empirical status | **F&T** | `empirical_calibration_provenance_unverified`, exposure `unknown`; `test_uncertified_caller_arrays_do_not_assert_a_guarantee` |
| A-06 | Area scaling `s(A)` sits outside the strict split-conformal construction | **EMP** / **RETRAIN** | Measured 97.34% scaled vs 90.24% unscaled; removing it requires redesign + retraining |
| A-07 | Coverage is marginal, not conditional; `group_conditional_guarantee` is `false` on every served path | **F&T** | Response field on every path; frontend wording |
| A-08 | The group-conditional component is uncalibrated at runtime in production | **F&T** (documented & tested) | `test_group_conformal_stays_isolated_from_the_production_path` |
| A-09 | A truly sound pipeline needs four disjoint partitions (train / selection / calibration / test) | **RETRAIN** | Documented in `conformal_predictor.py` module docstring and `CALIBRATION_VALIDITY_AND_GUARANTEE_STATUS.md` |

## B. Threshold reconciliation

| ID | Finding | Class | Evidence |
|:--|:--|:--|:--|
| B-01 | `44.583988` = exact 406th smallest absolute XGBoost val residual (`k = ceil(451·0.9) = 406`) | **EMP** | Reproduced in U8.4; method recorded in `THRESHOLD_RECONCILIATION.md` |
| B-02 | `44.676646` = `np.quantile(r, 406/450, method="linear")` | **EMP** | Reproduced in U8.4 |
| B-03 | `25.661027` = same procedure on `|r|/s(A)`, stored as `25.661` (difference 2.7e-5) | **EMP** | Reproduced in U8.4; re-verified against the artifact |
| B-04 | `45.68` is `44.68` mis-recorded (`+1.0033535536`) | **EMP** | Only interpolation reproduces `q_norm`; the same procedure on absolute residuals gives `44.68` |
| B-05 | `45.6798` (quoted in narrative docs) | **UNRES** | No variant reproduces it (closest: `method="higher"` → 45.5316) |
| B-06 | The moment `44.68 → 45.68` was typed | **UNRES** | Commit `8e7cf9c` hand-appended the block; no script writes those keys (grep-verified) |
| B-07 | Correcting the stored threshold to `44.676646` | **OUT-AUTH** | Replaces a model/evaluation artifact |
| B-08 | `90.47% = 408/451` coverage | **UNRES** | Not reproducible; reproduced values are 407/451 (90.24%) and 439/451 (97.34%) |

## C. Model selection and serving

| ID | Finding | Class | Evidence |
|:--|:--|:--|:--|
| C-01 | `best_model = "RandomForest"` is *correct* under the trainer's lowest-test-MAE rule (RF 17.486 < XGB 18.631) | **EMP** | `evaluation_results.json` test metrics |
| C-02 | Serving defaults to XGBoost despite `best_model` — a documented deployment choice, not an error | **F&T** (documented) | Model card "Served model decision"; `predictor.py` |
| C-03 | Both stored conformal thresholds belong to XGBoost, not RandomForest | **EMP** | `q_norm` exact match (25.661027 vs RF 25.306126) |
| C-04 | Absolute-threshold provenance is numerically proven, not documentarily proven | **UNRES** | No run id, timestamp or model hash in the conformal block |
| C-05 | Switching the served model to RandomForest | **OUT-AUTH** | Changes production predictions |

## D. API, serialization and frontend

| ID | Finding | Class | Evidence |
|:--|:--|:--|:--|
| D-01 | `method` advertises a guarantee the status denies | **F&T** | `METHOD_NAME`; `test_method_name_describes_construction_not_a_guarantee` |
| D-02 | Unavailable intervals returned a calibration source while having no interval | **F&T** | `calibration_source = None`; `test_serialized_unavailable_interval_reports_null_calibration_source`, `test_serialized_unavailable_interval_nulls_bounds_and_source` |
| D-03 | `Infinity`/`NaN` escaping into JSON | **F&T** | `Dict[str, Any]` annotation + FastAPI `inf → null`; `test_serialized_response_is_strict_json` |
| D-04 | Frontend could silently drop a backend status not present in its union | **F&T** | `test_every_guarantee_constant_is_declared_in_the_frontend_type` |
| D-05 | Frontend over-stated statistical validity for heuristic/empirical intervals | **F&T** | `NO_GUARANTEE_SUFFIX`, `GUARANTEE_FREE_STATUSES`; 21 frontend conformal tests |
| D-06 | Backward compatibility of response keys | **F&T** | `test_serialized_response_keeps_every_advertised_key` (20 keys) |
| D-07 | Guest/expert RBAC on the endpoint | **F&T** | `test_endpoint_rejects_unauthenticated_callers`, `test_endpoint_accepts_expert_and_guest_roles` |
| D-08 | Model-selection exposure visible in the API | **F&T** | `calibration_selection_exposure` on both predictors |

## E. Dataset and artifact provenance

| ID | Finding | Class | Evidence |
|:--|:--|:--|:--|
| E-01 | Authoritative split is `3,000 = 2,099 + 450 + 451` | **F&T** | `evaluation_results.json` → `dataset`; `data_leakage_audit_phase_b.json` |
| E-02 | `3,601 / 2,700` appears in narrative documents | **F&T** (corrected) | All current documents now state the artifact values |
| E-03 | Origin of `3,601` (= 2,700 + 450 + 451, i.e. a 3,600-record run) | **UNRES** | No artifact, log or manifest contains 3,600/3,601 records |
| E-04 | Worktree hash differs from git blob hash (`a4285bc8` vs `d2b5102a`) | **F&T** (documented) | 156 CR bytes: CRLF worktree 4104 B vs normalised LF 3948 B |
| E-05 | Historical digest `85C1972F…` | **UNRES** | Not reproducible from any revision; U8.3 mis-attributed it to a *commit* id `560ab24` |
| E-06 | CRLF/LF churn will regenerate hash confusion | **OUT-AUTH** | Fix is a repository-wide `.gitattributes` policy, not applied |
| E-07 | Protected artifacts unchanged by this phase | **F&T** | All four SHA-256 digests identical; `git status -- path` empty |

## F. Dead code and code quality

| ID | Finding | Class | Evidence |
|:--|:--|:--|:--|
| F-01 | `_load_q_hat_from_artifacts` dead code | **F&T** | Removed in U8.4; `test_legacy_threshold_loader_is_gone` |
| F-02 | Unused `_base` state and unused `ConformalPredictor` / `math` imports in `group_conformal.py` | **F&T** | `test_group_predictor_has_no_unused_base_predictor` |
| F-03 | `GLOBAL_METHOD` duplicated the served method string | **F&T** | Now `GLOBAL_METHOD = METHOD_NAME` |
| F-04 | Group-conformal isolation and unit correctness preserved | **F&T** | `test_group_conformal_stays_isolated_from_the_production_path`, group unit tests |

## G. Documentation and academic materials

| ID | Finding | Class | Evidence |
|:--|:--|:--|:--|
| G-01 | Guarantee vocabulary in submission documents | **F&T** / **F-NEV** | 15 documents + slide generator corrected |
| G-02 | Model card described a superseded model revision | **F&T** | 22 features / 300 / 6 / 0.05 verified from the artifact |
| G-03 | Speaker notes and viva answers taught an unsupportable claim | **F&T** | Rewritten to explain selection exposure and what a future split needs |
| G-04 | Numeric corrections are measured, not re-validated on real data | **F-NEV** | All coverage figures are single-split synthetic measurements |
| G-05 | U8.1–U8.4 audit reports | **Preserved** | Left byte-identical as historical record; supersession noted in U8.5 |

## H. Scientific validation

| ID | Finding | Class |
|:--|:--|:--|
| H-01 | All data is synthetic FAO-56 simulation | **RETRAIN** |
| H-02 | No IMD/CWC regional ET₀ calibration | **RETRAIN** |
| H-03 | No field pilot, no physical telemetry | **RETRAIN** |
| H-04 | Independent regional validation | **RETRAIN** |
