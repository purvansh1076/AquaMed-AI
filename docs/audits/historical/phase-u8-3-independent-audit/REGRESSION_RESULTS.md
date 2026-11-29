# AquaMedi AI — Independent Regression Results (U8.3)

**Document ID:** `REGRESSION_RESULTS.md`
**Date:** November 29, 2026
**Note:** every figure below was produced by this audit. No U8.2 count was reused.

---

## 1. Backend

**Command** (from `aquamedi-ai/backend/`):

```
PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --no-header
```

**Result**

```
968 passed, 5 warnings in 56.06s
```

| Metric | Value |
| :--- | ---: |
| Collected | 968 |
| Passed | **968** |
| Failed | 0 |
| Skipped | 0 |
| Errors | 0 |
| Warnings | 5 (`grep -c Warning` on the summary shows 6 lines, 5 distinct warnings + header) |
| Runtime | **56.06 s** (U8.2 reported 71.75 s — same count, faster machine state) |

Warnings are all environmental/pre-existing: 1 Starlette `BlockingPortal` deprecation,
3 SWIG builtin-type deprecations (OR-Tools), 1 XGBoost serialized-model advisory.

U8.2's claim of 968 is **independently confirmed**.

---

## 2. Frontend

### 2.1 Unit tests

```
npx vitest run
→ Test Files 13 passed (13) | Tests 115 passed (115) | Duration 51.92s
```

U8.2's claim of 115 / 13 is **independently confirmed**.

### 2.2 Type checking

```
npx tsc -b   → exit 0, no diagnostics
```

### 2.3 Production build

```
npm run build  → ✓ built in 796ms
```

One pre-existing advisory (not an error): `FarmerViewPage.tsx` is both statically and
dynamically imported, so the dynamic import does not split the chunk. Unrelated to U8.2.

### 2.4 Lint

```
npx oxlint  → Found 14 warnings and 0 errors. (65 files, 86 ms)
```

All 14 are `react(only-export-components)` fast-refresh advisories. The new
`ConformalIntervalNote.tsx` contributes the same class of advisory because it exports the
message constants its tests assert on — consistent with existing project patterns
(`CustomFarmPredictor.tsx` does the same). **0 errors.**

---

## 3. Conformal-Scoped Suites (subset, independently run)

| File | Passed |
| :--- | ---: |
| `tests/test_conformal_calibration_provenance.py` | 85 |
| `tests/test_conformal_api_serialization.py` | 8 |
| `tests/test_group_conformal.py` | 2 |
| `tests/test_group_conformal_remediation.py` | 13 |
| `tests/test_agronomy.py` | 5 |

---

## 4. Assertion Audit (no weakening)

* No test was deleted or skipped in the working tree (`git diff` shows only additions to
  `test_group_conformal.py` / `test_group_conformal_remediation.py`).
* One pre-existing assertion was **replaced with four stricter ones** in
  `test_conformal_predictor_transparency_metadata`: the old
  `"marginal statistical confidence"` string check became `guarantee_status`,
  `threshold_units`, `calibration_partition`, `required_calibration_size` plus new wording.
  This is a strengthening, not a relaxation, and it is justified by the removed overclaim.
* The API suite's insufficient-calibration test no longer mocks `predict_interval`; it
  patches only `calibration_sample_size` on the real singleton, so production logic runs.

---

## 5. Reproducibility Notes

* `-p no:cacheprovider` + `PYTHONDONTWRITEBYTECODE=1` were used so the audit leaves no
  `.pytest_cache` or new `__pycache__` entries.
* A pre-existing stale `backend/app/ml/__pycache__/conformal_predictor.cpython-312.pyc`
  exists (ignored by Git). It does not affect results — Python recompiles on import.
* Numerical reproduction scripts ran from the system temp directory and were deleted.

---

## 6. Regression Verdict

**No regression.** Backend, frontend, types, build and lint all pass on independent
execution, with counts matching the U8.2 report. Test quality is unchanged or improved.
The defects recorded in this audit are claim/metadata defects that no test could have
caught, because the tests encode the same (partly incorrect) claims.
