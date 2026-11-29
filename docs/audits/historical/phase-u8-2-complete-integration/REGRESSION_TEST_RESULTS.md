# AquaMedi AI — Regression Test Results (U8.2)

**Document ID:** `REGRESSION_TEST_RESULTS.md`
**Date:** November 28, 2026
**Executed by:** U8.2 implementation run, on the live working tree

---

## 1. Backend

**Command** (from `aquamedi-ai/backend/`):

```
PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --no-header
```

`-p no:cacheprovider` and `PYTHONDONTWRITEBYTECODE=1` were used so the run leaves no
`.pytest_cache` or `__pycache__` residue in the tree being audited. This does not change
collection or execution semantics.

**Result**

```
968 passed, 5 warnings in 71.75s (0:01:11)
```

| Metric | Value |
| :--- | ---: |
| Collected | 968 |
| Passed | **968** |
| Failed | 0 |
| Skipped | 0 |
| Errors | 0 |
| Warnings | 5 |
| Runtime | 71.75 s |

Collection count was independently confirmed with `--collect-only`:
`968 tests collected in 3.24s`.

### 1.1 Conformal-scoped files

| File | Passed |
| :--- | ---: |
| `tests/test_conformal_calibration_provenance.py` (new) | 85 |
| `tests/test_conformal_api_serialization.py` (extended, was 4) | 8 |
| `tests/test_group_conformal.py` | 2 |
| `tests/test_group_conformal_remediation.py` | 13 |
| `tests/test_agronomy.py` (incl. 2 conformal API tests) | 5 |

### 1.2 Warnings (5, all pre-existing, none introduced by U8.2)

1 × `DeprecationWarning` — `starlette.testclient` `anyio.abc.BlockingPortal` alias.
3 × `DeprecationWarning` — SWIG builtin types (`SwigPyPacked`, `SwigPyObject`, `swigvarlink`) from the OR-Tools dependency.
1 × `UserWarning` — XGBoost serialized-model version advisory raised while loading the existing artifact.

No warning originates in code changed by this phase.

### 1.3 One pre-existing assertion updated (documented)

`tests/test_group_conformal_remediation.py::test_conformal_predictor_transparency_metadata`
asserted `"marginal statistical confidence" in interpretation`. That sentence was removed
because the served construction applies an area multiplier outside the strict
split-conformal guarantee, so the phrasing was an overclaim (see
`CONFORMAL_STATISTICAL_VALIDATION.md` §3.2). The assertion was **replaced with four
stricter ones** (`guarantee_status`, `threshold_units`, `calibration_partition`,
`required_calibration_size`) plus the new wording — coverage increased, not weakened.
An inline comment in the test records the reason.

No test was deleted, skipped, or loosened.

---

## 2. Frontend

### 2.1 Unit tests

**Command** (from `aquamedi-ai/frontend/`): `npx vitest run`

```
Test Files  13 passed (13)
Tests       115 passed (115)
Duration    60.37s
```

| Metric | Value |
| :--- | ---: |
| Files | 13 (was 12) |
| Tests | **115** (was 97) |
| Failed | 0 |
| New file | `src/tests/ConformalInterval.test.tsx` — 18 tests |

### 2.2 Type checking

`npx tsc -b` → **exit 0**, no diagnostics.

### 2.3 Production build

`npm run build` (`tsc -b && vite build`) → **success in 1.25 s**.

Emitted chunks include `PredictionsPage-*.js` at 45.48 kB (gzip 10.31 kB). One
pre-existing advisory remains: `FarmerViewPage.tsx` is both statically and dynamically
imported, so the dynamic import does not split the chunk. This is unrelated to U8.2 and
was not touched.

### 2.4 Lint

`npx oxlint` → **0 errors, 14 warnings** across 65 files (119 ms).

All 14 are pre-existing `react(only-export-components)` fast-refresh advisories on files
that export constants alongside components. The new
`ConformalIntervalNote.tsx` follows the same existing pattern (it exports the
`CONFORMAL_UNAVAILABLE_MESSAGE` / `COVERAGE_BASIS_TEXT` constants its tests assert on) and
is reported in the same advisory class, not as an error.

---

## 3. Baselines That Do Not Reconcile

Two earlier documents state counts that do not match this repository:

* U7.5 reports "872 backend / 95 frontend"; U8.1 reports "872 backend / 97 frontend /
  12 test files". Actual today: **968 backend / 115 frontend / 13 files**.
* U8.1 predicted "865 baseline + 7 new edge-case tests = 872". The ported remediation file
  actually contains **13** test functions (10 more than the 3 at `HEAD`), and the API file
  gained 4. The 872 figure is therefore stale and must not be used as a gate.

The full backend suite was **not** run before this phase (the preceding step was a
read-only provenance audit), so 968 is a post-change figure only. It is reported as
measured, not as a delta against a verified baseline.

---

## 4. Not Run

* No browser/end-to-end test of the frontend against a live backend.
* No coverage report generation (`test:coverage`).
* No Docker/compose, deployment or migration commands.
