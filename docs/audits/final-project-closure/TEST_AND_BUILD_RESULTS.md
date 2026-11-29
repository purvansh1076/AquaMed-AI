# Test and Build Results

**Executed:** 2026-11-28, from the repository root `aquamedi-ai/`
**Method:** complete suites, no test selection, no skips, no assertion changes.

---

## 1. Backend

```
cd backend
PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --no-header
```

```
collected 1008 items
...
1008 passed, 5 warnings in 59.77s
BACKEND_EXIT=0
```

Warnings (all pre-existing, none caused by U8.2–U8.5):

1. `starlette/testclient.py` — `anyio.abc.BlockingPortal` deprecation.
2.–4. `importlib._bootstrap` — `SwigPyPacked` / `SwigPyObject` / `swigvarlink` have no `__module__` attribute.
5. `xgboost/core.py` — loading a model serialized by an older XGBoost version.

Conformal/statistical modules exercised in this run:

| Test module | Purpose |
|---|---|
| `test_final_remediation_u8_5.py` | 16 tests: attestation rules, status transitions, type parity, RBAC isolation, artifact pins |
| `test_statistical_honesty_u8_4.py` | 24 tests: no guarantee claim, method text, exposure, interpretation matching |
| `test_conformal_calibration_provenance.py` | 85 tests: artifact loading, fallback, malformed blocks, exact-vs-stored threshold |
| `test_conformal_api_serialization.py` | 8 tests: JSON `null` instead of `inf`/`NaN` |
| `test_group_conformal.py`, `test_group_conformal_remediation.py` | 2 + 13 tests: group/pooled metadata, insufficient calibration |
| `test_security_rbac.py` | 13 tests: token, hashing, rate limit, role matrix |

---

## 2. Frontend

```
cd frontend
npx vitest run
```

```
Test Files  13 passed (13)
     Tests  119 passed (119)
  Duration  71.70s
VITEST_EXIT=0
```

Per-file: App 5, WelcomeAndAuth 11, ViewMode 12, FarmerPortal 6, SidebarAndLanguageUX 10, CustomFarmPredictor 10,
Explainability 14, Components 9, OverviewAuthenticity 3, AgronomicComparisonCard 4, api 5, ScenarioPages 8,
**ConformalInterval 22**.

The ConformalInterval file grew from 21 to 22 in this review: one test asserts that `guarantee_status =
'unverified'` also carries the no-guarantee caveat (see `FRONTEND_REVIEW.md`, F-01).

`src/tests/ViewMode.test.tsx` and others emit React `act(...)` warnings on stderr. These are test-harness noise
from asynchronous provider updates; they are pre-existing and do not affect pass/fail.

---

## 3. TypeScript

```
npx tsc -b
TSC_EXIT=0
```

---

## 4. Production build

```
npm run build   # tsc -b && vite build
✓ 2504 modules transformed.
✓ built in 970ms
BUILD_EXIT=0
```

Largest chunks: `charts` 421 kB (gzip 119 kB), `vendor` 266 kB (gzip 85 kB), `index` 112 kB (gzip 26 kB).
Build advisory (pre-existing): `[INEFFECTIVE_DYNAMIC_IMPORT] src/pages/FarmerViewPage.tsx` is both statically and
dynamically imported, so code-splitting does not move it to a separate chunk.

---

## 5. Lint

```
npx oxlint
Found 14 warnings and 0 errors.
Finished in 68ms on 65 files with 116 rules using 16 threads.
OXLINT_EXIT=0
```

The 14 warnings are unchanged from U8.5 and are stylistic:

* `react(only-export-components)` — context/hook and constant exports co-located with components
  (`ViewModeContext`, `AuthContext`, `ScenarioContext`, `ConformalIntervalNote`, `CustomFarmPredictor`);
* `react(set-state-in-effect)` — synchronous state updates in two effects (`ScenarioContext`, `MainLayout`);
* `eslint(no-misleading-character-class)` — emoji regex in `FarmerViewPage` (2 occurrences).

None is an error, and none is suppressed.

---

## 6. Comparison with the U8.5 baseline

| Gate | U8.5 baseline | This closure | Delta |
|---|---|---|---|
| Backend tests | 1008 passed | **1008 passed** | 0 |
| Backend warnings | 5 | 5 | 0 |
| Frontend tests | 118 in 13 files | **119 in 13 files** | +1 (new `unverified` caveat test) |
| TypeScript | clean | **clean** | 0 |
| Production build | success | **success** | 0 |
| Oxlint | 0 errors / 14 warnings | **0 errors / 14 warnings** | 0 |

No regression, no new warning, and no test removed, skipped or weakened. The single test-count increase is the
added regression test for the frontend `unverified` caveat.

---

## 7. Not performed

* No browser click-through, screenshot or end-to-end run of the UI.
* No deployment or hosted-environment test.
* No retraining, no artifact regeneration, no coverage re-derivation from raw residuals.
* No load, accessibility or security-penetration testing beyond the RBAC suite.

These are stated as limitations, not as passes.
