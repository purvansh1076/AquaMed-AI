# Test and Regression Results (U8.4)

All commands were run from the repository root (`aquamedi-ai/`) on the branch's existing working tree.
No test was skipped, weakened, or loosened; two pre-existing assertions were **updated** because the value
they pinned was itself the defect (`Nominal marginal coverage under the calibration assumptions.` →
`… target under empirical calibration.`).

---

## 1. Exact commands and results

| # | Command | Exit | Result |
|:--|:--|:--:|:--|
| 1 | `cd backend && PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --no-header` | **0** | **990 passed, 5 warnings in 58.16 s** |
| 2 | `cd frontend && npx vitest run` | **0** | **117 passed / 13 files**, 78.77 s |
| 3 | `cd frontend && npx tsc -b` | **0** | no diagnostics |
| 4 | `cd frontend && npm run build` | **0** | `✓ built in 826ms` (vite) |
| 5 | `cd frontend && npx oxlint` | **0** | **0 errors, 14 warnings**, 62 ms, 65 files |
| 6 | `cd aquamedi-ai && git status --porcelain -- backend/data` | 0 | **empty** (no artifact touched) |

### Warnings (unchanged set)

- Backend, 5 warnings: `starlette.testclient` `anyio.abc.BlockingPortal` deprecation; three SWIG
  `builtin type … has no __module__` deprecations; one XGBoost "loading a serialized model from an older
  version" `UserWarning` raised while unpickling `xgb_model.joblib`. All pre-date this phase.
- Frontend, 14 `oxlint` warnings, identical count to the pre-remediation baseline; no new warning was
  introduced. Build advisory `[INEFFECTIVE_DYNAMIC_IMPORT] src/pages/FarmerViewPage.tsx` is pre-existing
  and does not fail the build.

### Delta against the U8.3 baseline

| Suite | U8.3 | U8.4 | Delta |
|:--|--:|--:|--:|
| Backend pytest | 968 | **990** | **+22** (all from the new file) |
| Frontend vitest | 115 | **117** | **+2** (frontend wording) |
| `tsc -b` | 0 | 0 | — |
| `npm run build` | 796 ms | 826 ms | normal variance |
| `oxlint` | 0 errors / 14 warnings | 0 errors / 14 warnings | — |

## 2. What the new backend tests cover

`backend/tests/test_statistical_honesty_u8_4.py` — **22 tests**:

| Requirement (§8) | Tests |
|:--|:--|
| Early-stopping / model-selection provenance | `test_xgboost_training_uses_validation_split_for_early_stopping`, `test_training_docstring_does_not_claim_an_untouched_validation_split`, `test_calibration_module_documents_model_selection_exposure`, `test_calibration_provenance_records_model_selection_exposure` |
| Accurate method naming | `test_method_names_do_not_assert_a_guarantee` (parametrized over `METHOD_NAME`, `GLOBAL_METHOD`, `GROUP_METHOD`), `test_served_predictor_never_claims_a_guarantee` |
| No unsupported finite-sample guarantee | `test_artifact_backed_normalised_path_is_empirical_not_nominal`, `test_guarantee_labels_are_mutually_distinct`, `test_interpretation_matches_guarantee_status_for_every_state` |
| Explicit calibration may still claim nominal validity | `test_explicit_calibration_set_may_still_claim_nominal_validity` |
| Serialized response metadata (not constants) | `test_serialized_response_method_agrees_with_guarantee_status`, `test_serialized_response_carries_selection_exposure` |
| Unavailable interval metadata | `test_unavailable_global_interval_reports_no_calibration_source`, `test_unavailable_group_interval_reports_no_calibration_source`, `test_serialized_unavailable_interval_reports_null_calibration_source` |
| Group fallback / isolation | `test_group_conformal_artifact_defaults_claim_no_guarantee`, `test_group_conformal_calibrated_arrays_keep_nominal_label` |
| Dead code actually removed | `test_legacy_threshold_loader_is_gone`, `test_group_predictor_has_no_unused_base_predictor` |
| Threshold calculation, units, pairing | `test_recorded_threshold_is_pinned_and_conservative` |

The serialized tests parse the **real HTTP response body** from
`POST /api/v1/predictions/conformal-interval` through the real router and JWT auth, including a
`monkeypatch` of the served singleton's calibration size to reach the genuine unavailable branch. None
asserts a hand-written dictionary.

## 3. Frontend tests

`frontend/src/tests/ConformalInterval.test.tsx` — **20 tests** (was 18):

| Test | Purpose |
|:--|:--|
| `states that no finite-sample guarantee is claimed for the served interval` | for a heuristic interval the rendered note contains "no distribution-free finite-sample guarantee is claimed" and "model-selection-exposed", and never contains "guaranteed" |
| `omits the no-guarantee caveat for a nominal exchangeability claim` | the caveat is not appended where exchangeability is explicitly claimed |

Updated assertion: the marginal basis text is now `Nominal marginal coverage target under empirical
calibration.` (was `… under the calibration assumptions.`).

## 4. Files modified in this phase

Modified (whole-tree total is 9 `M`, of which 3 are from U8.4):

| File | U8.4 | Change |
|:--|:--:|:--|
| `backend/app/ml/conformal_predictor.py` | ✅ | docstring, `METHOD_NAME`, `GUARANTEE_EMPIRICAL`, `calibration_selection_exposure`, null source when unavailable, dead loader removed |
| `backend/app/ml/group_conformal.py` | ✅ | guarantee wording removed, `_base` + `import math` removed, empirical branch, null source when unavailable |
| `backend/app/api/agronomy_routes.py` | ✅ | endpoint description no longer promises guaranteed bounds |
| `docs/AQUAMEDI_AI_MODEL_CARD.md` | ✅ | dataset counts, empirical status, limitations |
| `frontend/src/components/predictions/ConformalIntervalNote.tsx` | ✅ | no-guarantee wording |
| `frontend/src/tests/ConformalInterval.test.tsx` | ✅ | 2 new tests, 1 updated assertion |
| `frontend/src/types/api.ts` | ✅ | new guarantee value + exposure type |
| `backend/tests/test_statistical_honesty_u8_4.py` | ✅ (new) | 22 tests |
| `backend/app/ml/predictor.py` | — | pre-existing U8.2 change (`crop_type` pass-through), untouched |
| `backend/tests/test_group_conformal.py` | — | pre-existing U8.2 change, untouched |
| `backend/tests/test_group_conformal_remediation.py` | — | pre-existing U8.2 change, untouched |
| `frontend/src/pages/PredictionsPage.tsx` | — | pre-existing U8.2 change, untouched |
| `backend/tests/test_conformal_api_serialization.py` | — | pre-existing U8.2 file, untouched |
| `backend/tests/test_conformal_calibration_provenance.py` | — | pre-existing U8.2 file, untouched |

Added documentation (10 files): `docs/audits/phase-u8-4-statistical-honesty-remediation/`
`U8_4_EXECUTIVE_SUMMARY.md`, `CALIBRATION_VALIDITY_CORRECTION.md`, `THRESHOLD_RECONCILIATION.md`,
`MODEL_THRESHOLD_PROVENANCE.md`, `API_METADATA_REMEDIATION.md`, `DEAD_CODE_AND_METADATA_CLEANUP.md`,
`ARTIFACT_HASH_HISTORY.md`, `DATASET_COUNT_RECONCILIATION.md`, `TEST_AND_REGRESSION_RESULTS.md`,
`REMAINING_LIMITATIONS.md`.

**Deleted files: 0.**

## 5. Artifact verification

| Check | Result |
|:--|:--|
| `git status --porcelain -- backend/data` | **empty** |
| Tracked files under `backend/data` | 60, all identical to `HEAD` |
| `evaluation_results.json` | `a4285bc8…` (identical before/after) |
| `xgb_model.joblib` | `0b320f07…` (identical before/after) |
| `rf_model.joblib` | `84d37e0d…` (identical before/after) |
| `encoders.joblib` | `bdaa3f8e…` (identical before/after) |

No model or evaluation artifact was modified, regenerated, or replaced.

## 6. Final Git state

```
HEAD        54e743d2031c7b46f02a10ff8dcb93fa5992555f   (unchanged)
branch      fix/submission-audit-2026-11-22             (unchanged)
staged      none
stash       none
modified    9
untracked   42
deleted     0
```

Nothing was staged, committed, pushed, merged, rebased, cherry-picked, tagged or deployed. All work from
U8.1–U8.3 remains present and unmodified apart from the four U8.4 source edits and one model-card edit
listed in §4.

## 7. Temporary artifacts

Two throwaway reproduction scripts were kept **outside** the repository
(`Technical Seminar/u84_threshold_repro.py`, `Technical Seminar/u84_probe_456798.py`), used to recompute
every threshold figure and coverage percentage, and deleted afterwards. They are not part of the
repository and are not required to reproduce any result in these documents: each figure's derivation is
stated explicitly in `THRESHOLD_RECONCILIATION.md`.

## 8. What these results do and do not prove

**Do prove:** the code paths, API serialization, frontend wording, and documentation now agree; the
contradictory guarantee claim cannot return without a test failing; the artifacts are unchanged.

**Do not prove:** that the interval has valid finite-sample coverage. Empirical coverage on one 451-record
synthetic test split is 90.24% unscaled / 97.34% area-scaled, and passing tests are not evidence of
statistical validity.
