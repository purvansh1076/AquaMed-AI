# AquaMedi AI — Frontend Integration Validation (U8.2)

**Document ID:** `FRONTEND_INTEGRATION_VALIDATION.md`
**Date:** November 28, 2026

---

## 1. Changes

| File | Change |
| :--- | :--- |
| `frontend/src/types/api.ts` | New `ConformalInterval` interface + `ConformalCoverageType`, `ConformalStatus`, `ConformalGuaranteeStatus`, `ConformalThresholdUnits` unions; `PredictionResponse.conformal_interval` retyped to `ConformalInterval \| null` |
| `frontend/src/components/predictions/ConformalIntervalNote.tsx` | **New** presentational component covering all four states |
| `frontend/src/pages/PredictionsPage.tsx` | Inline conditional replaced by the component (layout and styles unchanged) |
| `frontend/src/tests/ConformalInterval.test.tsx` | **New** — 18 tests |

No page layout, navigation, dashboard card or design token was modified.

## 2. State Model

`isIntervalUnavailable()` treats the interval as unavailable when **any** of:

* `status === 'INSUFFICIENT_CALIBRATION_DATA'`
* `guarantee_status === 'unavailable'`
* `coverage_type === 'unavailable'`
* `upper_bound_m3` is `null` or `undefined`
* `upper_bound_m3` is a non-finite number (`Infinity`)

This is deliberately redundant: the backend may flag the status, null the bound, or both,
and a partially populated legacy payload still degrades safely. A missing upper bound is
never rendered as an ordinary interval, and `Infinity` is never printed.

## 3. Wording (as required)

| State | Rendered text |
| :--- | :--- |
| `unavailable` | "(Prediction interval unavailable because calibration data is insufficient.)" |
| `marginal` | "(90% interval: 52.1 m³ – 97.9 m³) Nominal marginal coverage under the calibration assumptions." |
| `group_specific` | "… Group-specific calibration; coverage depends on within-group exchangeability." |
| `marginal_fallback` | "… Using pooled/global calibration; group-specific coverage is not established." |

The previous rendering collapsed `marginal_fallback` into a generic "marginal" label,
hiding the CP-02 fallback signal from the user. That is fixed.

No text asserts that an individual prediction has a 90% probability of containing the true
value; `test_conformal_note` includes an explicit negative assertion for the words
"probability" and "guaranteed to contain".

`fallback_reason` is preserved on the typed model for callers that surface it; the note
does not paraphrase it into an invented explanation.

## 4. Test Coverage (18 tests)

| Group | Cases |
| :--- | ---: |
| Finite interval | 4 — bounds + wording, missing `confidence_level`, missing `coverage_type`, no individual-probability language |
| Nullable bounds | 3 — null upper, missing upper, non-finite upper |
| Insufficient calibration | 2 — status flag, `guarantee_status=unavailable` with numeric bounds |
| Calibration basis | 3 — group-specific, pooled fallback, fallback reason preserved |
| Absent interval | 2 — `null`, `undefined` render nothing |
| `isIntervalUnavailable` unit matrix | 4 |

Full suite: **115 tests / 13 files, all passing** (`REGRESSION_TEST_RESULTS.md`).

## 5. Verification Performed

* `npx tsc -b` — exit 0 (strict type checking, including the new unions).
* `npx vitest run` — 115 passed.
* `npm run build` — production bundle built in 1.25 s.
* `npx oxlint` — 0 errors (14 pre-existing style warnings).

## 6. Not Verified

The component was **not** viewed in a running browser, and the page was not clicked
through end-to-end against a live backend. Verification is by unit tests, type checking
and a successful production build only.
