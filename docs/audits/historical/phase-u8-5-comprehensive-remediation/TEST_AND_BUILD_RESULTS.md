# Test and Build Results — Phase U8.5

All commands were executed locally on the user's Windows machine (Git Bash) against the working tree
at HEAD `54e743d2031c7b46f02a10ff8dcb93fa5992555f`. Exit codes are captured with `PIPESTATUS` so that
piping through `tail` cannot mask a failure.

---

## 1. Backend

```bash
cd backend
PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --no-header
```

```
====================== 1008 passed, 5 warnings in 56.78s ======================
PYTEST_EXIT=0
```

| Metric | Value |
|:--|:--|
| Tests passed | **1008** |
| Failed | 0 |
| Skipped / xfailed | 0 |
| Warnings | 5 |
| Duration | 56.78 s |
| Exit code | **0** |

### 1.1 Warnings (all pre-existing, none introduced by this phase)

| # | Warning | Source |
|:--:|:--|:--|
| 1 | `anyio.abc.BlockingPortal` alias is deprecated | `starlette/testclient.py` |
| 2–4 | builtin type `SwigPyPacked` / `SwigPyObject` / `swigvarlink` has no `__module__` | SWIG bindings (OR-Tools) |
| 5 | "loading a serialized model … from an older version of XGBoost" | `test_agronomy.py::test_xgboost_unpickled_base_score_calibration` |

Warning count is unchanged from U8.4.

## 2. Frontend

```bash
cd frontend
npx vitest run
```

```
 ✓ src/tests/ConformalInterval.test.tsx (21 tests) 114ms
 Test Files  13 passed (13)
      Tests  118 passed (118)
   Duration  71.50s
VITEST_EXIT=0
```

```bash
npx tsc -b
# TSC_EXIT=0

npm run build
# ✓ built in 998ms
# BUILD_EXIT=0

npx oxlint
# Found 14 warnings and 0 errors.
# Finished in 79ms on 65 files with 116 rules using 16 threads.
# LINT_EXIT=0
```

| Check | Result | Exit code |
|:--|:--|:--:|
| Vitest | 118 passed / 13 files | **0** |
| TypeScript (`tsc -b`) | no errors | **0** |
| Production build | built in 998 ms | **0** |
| Lint (`oxlint`) | 0 errors, 14 warnings | **0** |

### 2.1 Build advisory (pre-existing)

```
[INEFFECTIVE_DYNAMIC_IMPORT] src/pages/FarmerViewPage.tsx is dynamically imported by src/App.tsx
but also statically imported by src/layouts/MainLayout.tsx, dynamic import will not move module
into another chunk.
```

Not a failure; unchanged by this phase.

## 3. Test-count deltas

| Suite | U8.4 baseline | U8.5 final | Delta |
|:--|--:|--:|--:|
| Backend | 990 | **1008** | **+18** |
| Frontend | 117 | **118** | **+1** |
| oxlint warnings | 14 | 14 | 0 |

Composition of the +18 backend tests:

| File | Delta | Why |
|:--|--:|:--|
| `tests/test_final_remediation_u8_5.py` (new) | +16 | caller-supplied provenance, guarantee eligibility, frontend-type parity, isolation, serialization, RBAC, artifact pins |
| `tests/test_statistical_honesty_u8_4.py` | +2 | one test split into two (`explicit` vs `declared`), and group-conformal split into two |
| `tests/test_conformal_calibration_provenance.py` | 0 | one test renamed and strengthened, same count |

**No test was deleted, skipped, xfailed or loosened.**

### 3.1 Tests whose pinned expectation was itself the defect

Four pre-existing assertions encoded the behaviour this phase was ordered to remove (caller-supplied
arrays ⇒ `nominal_exchangeability_assumed`). They were **updated to assert the corrected contract and
strengthened**, not weakened:

| Test | Before | After |
|:--|:--|:--|
| `test_explicit_calibration_set_may_still_claim_nominal_validity` | explicit ⇒ nominal | split into two: explicit ⇒ uncertified; declared ⇒ nominal |
| `test_group_conformal_calibrated_arrays_keep_nominal_label` | calibrated ⇒ nominal | split into two: undeclared ⇒ uncertified; declared ⇒ nominal |
| `test_only_normalised_construction_claims_nominal_guarantee` | explicit ⇒ nominal | renamed; now asserts all three paths |
| `test_interpretation_matches_guarantee_status_for_every_state` | 2 states | 3 states, plus a "not established" assertion |

## 4. New coverage in this phase

| Mandate requirement | Test |
|:--|:--|
| Method naming | `test_method_name_describes_construction_not_a_guarantee`, `test_route_description_does_not_claim_a_guarantee` |
| Guarantee-status eligibility | `test_artifact_backed_calibration_is_never_nominal`, `test_nominal_label_requires_an_explicit_opt_in` |
| Caller-supplied provenance | `test_caller_supplied_arrays_are_not_automatically_nominal`, `test_uncertified_caller_arrays_do_not_assert_a_guarantee` |
| Early-stopping exposure | `test_xgboost_training_uses_validation_split_for_early_stopping`, `test_serialized_response_carries_selection_exposure` |
| Artifact-backed calibration | `test_served_calibration_matches_the_unchanged_artifact` |
| Threshold calculation and units | `test_area_scale_is_applied_exactly_once`, `test_threshold_units_and_construction_are_explicit` |
| Model / threshold identity | `test_group_conformal_artifact_defaults_claim_no_guarantee`, `test_recorded_threshold_is_pinned_and_conservative` |
| Unknown provenance | `test_unknown_provenance_reports_unverified` |
| Unavailable interval metadata | `test_serialized_unavailable_interval_nulls_bounds_and_source` |
| Null serialization | `test_serialized_response_is_strict_json` |
| Frontend statistical wording | 21 tests in `ConformalInterval.test.tsx` |
| Backward compatibility | `test_serialized_response_keeps_every_advertised_key`, `test_every_guarantee_constant_is_declared_in_the_frontend_type` |
| Authentication and RBAC | `test_endpoint_rejects_unauthenticated_callers`, `test_endpoint_accepts_expert_and_guest_roles` |
| Group conformal isolation | `test_group_conformal_stays_isolated_from_the_production_path` |

## 5. Artifact integrity

| Artifact | SHA-256 (before = after) |
|:--|:--|
| `evaluation_results.json` | `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d` |
| `xgb_model.joblib` | `0b320f0730fa4c57863a4435c40139fa433cd248cd2991f915a5a657efd97d56` |
| `rf_model.joblib` | `84d37e0d80cf37aa058acaec4fef850c90a10f6c80000d260bebc14dadd11d75` |
| `encoders.joblib` | `bdaa3f8e9332242e49d5feee737ada7d908ef89f8adcadce5d5cbaf1b9fa32dd` |

`git status --porcelain -- backend/data` → empty.
`git diff --stat -- backend/data` → empty.

## 6. Working tree

| Item | Count |
|:--|--:|
| Branch | `fix/submission-audit-2026-11-22` |
| HEAD | `54e743d2031c7b46f02a10ff8dcb93fa5992555f` (unchanged) |
| Staged changes | **0** |
| Stashes | **0** |
| Deleted files | **0** |
| Modified files | **28** |
| Untracked entries | **13** (directories counted once) |

### 6.1 Modified (28)

Pre-existing before U8.5 (9, preserved):

```
backend/app/api/agronomy_routes.py
backend/app/ml/conformal_predictor.py
backend/app/ml/group_conformal.py
backend/app/ml/predictor.py
backend/tests/test_group_conformal.py
backend/tests/test_group_conformal_remediation.py
docs/AQUAMEDI_AI_MODEL_CARD.md
frontend/src/pages/PredictionsPage.tsx
frontend/src/types/api.ts
```

Newly modified by U8.5 (19):

```
RELEASE_NOTES.md
docs/AQUAMEDI_AI_AI_ML_VALIDATION.md
docs/AQUAMEDI_AI_API_REFERENCE.md
docs/AQUAMEDI_AI_FEATURE_MATRIX.md
docs/AQUAMEDI_AI_FINAL_ACCEPTANCE_REPORT.md
docs/AQUAMEDI_AI_FINAL_ML_CONSISTENCY_AUDIT.md
docs/AQUAMEDI_AI_FINAL_ML_MODEL_INTEGRITY_REPORT.md
docs/AQUAMEDI_AI_FINAL_QA_REPORT.md
docs/AQUAMEDI_AI_FINAL_READINESS_REPORT.md
docs/AQUAMEDI_AI_IMPLEMENTATION_REPORT.md
docs/AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md
docs/AQUAMEDI_AI_MASTER_ARCHITECTURE.md
docs/AQUAMEDI_AI_PROJECT_REPORT.md
docs/AQUAMEDI_AI_RELEASE_NOTES_V1.0.md
docs/AQUAMEDI_AI_SEMINAR_SPEAKER_NOTES.md
docs/AQUAMEDI_AI_SYSTEM_ARCHITECTURE.md
docs/AQUAMEDI_AI_VIVA_QUESTIONS.md
docs/PR_DESCRIPTION.md
scripts/generate_seminar_presentation.py
```

### 6.2 Untracked (13 entries)

Added by U8.5:

```
backend/tests/test_final_remediation_u8_5.py
docs/audits/phase-u8-5-comprehensive-remediation/     (11 documents)
```

Preserved from earlier phases (11 entries):

```
backend/tests/test_conformal_api_serialization.py
backend/tests/test_conformal_calibration_provenance.py
backend/tests/test_statistical_honesty_u8_4.py
docs/archive/audits/phase-u7-3-conformal-remediation/
docs/audits/phase-u8-1-integration-feasibility/
docs/audits/phase-u8-2-complete-integration/
docs/audits/phase-u8-2-preintegration/
docs/audits/phase-u8-3-independent-audit/
docs/audits/phase-u8-4-statistical-honesty-remediation/
frontend/src/components/predictions/
frontend/src/tests/ConformalInterval.test.tsx
```

### 6.3 Untracked directories expanded

```
docs/audits/phase-u8-5-comprehensive-remediation/
├── U8_5_FINAL_EXECUTIVE_SUMMARY.md
├── COMPLETE_FINDINGS_REGISTER.md
├── CALIBRATION_VALIDITY_AND_GUARANTEE_STATUS.md
├── THRESHOLD_RECONCILIATION.md
├── MODEL_SELECTION_AND_SERVING_PROVENANCE.md
├── API_FRONTEND_CONSISTENCY.md
├── DATASET_AND_ARTIFACT_PROVENANCE.md
├── ACADEMIC_DOCUMENTATION_AUDIT.md
├── TEST_AND_BUILD_RESULTS.md
├── REMAINING_LIMITATIONS_AND_FUTURE_WORK.md
└── FINAL_SUBMISSION_READINESS.md
```

## 7. What was not verified

- **No browser or UI interaction testing.** The frontend change is a rendered string and a status set;
  it is covered by unit tests, not by clicking through the running application.
- **No live end-to-end deployment test.** The API contract is exercised through FastAPI `TestClient`,
  not a deployed Worker or container.
- **No external or real-data validation.** All coverage figures are single-split synthetic
  measurements.
