# Frontend Review

**Scope:** React/TypeScript rendering of the conformal interval and its statistical status. No redesign was
performed; the existing government/NIC visual identity is preserved.

---

## 1. Components

| File | Role |
|---|---|
| `frontend/src/components/predictions/ConformalIntervalNote.tsx` | Renders bounds, coverage basis and no-guarantee caveat; owns the unavailable state |
| `frontend/src/pages/PredictionsPage.tsx` | Places the note beside each point prediction; labels benchmark figures "STATIC REFERENCE VALUES" |
| `frontend/src/types/api.ts` | `ConformalInterval`, `ConformalGuaranteeStatus`, `ConformalSelectionExposure`, `ConformalThresholdUnits` |
| `frontend/src/utils/formatters.ts` | `formatWater` → `"52.1 m³"` |

---

## 2. Status coverage

Every backend status is mapped explicitly.

| `guarantee_status` | UI behaviour |
|---|---|
| `nominal_exchangeability_assumed` | Interval + marginal basis text, **no** caveat (caller attested independence) |
| `heuristic_area_scaled_no_finite_sample_guarantee` | Interval + basis + `NO_GUARANTEE_SUFFIX` |
| `empirical_calibration_model_selection_exposed` | Interval + basis + `NO_GUARANTEE_SUFFIX` |
| `empirical_calibration_provenance_unverified` | Interval + basis + `NO_GUARANTEE_SUFFIX` |
| `unverified` | Interval + basis + `NO_GUARANTEE_SUFFIX` (**added in this review**) |
| `unavailable` | `CONFORMAL_UNAVAILABLE_MESSAGE`; no bounds, no `m³` |

`NO_GUARANTEE_SUFFIX` reads: *"Area-scaled and model-selection-exposed calibration; no distribution-free
finite-sample guarantee is claimed."*

Basis text distinguishes the three coverage types:

* `marginal` → "Nominal marginal coverage target under empirical calibration."
* `marginal_fallback` → "Using pooled/global calibration; group-specific coverage is not established."
* `group_specific` → "Group-specific calibration; coverage depends on within-group exchangeability."

---

## 3. Unavailable-state rules

`isIntervalUnavailable()` returns `true` when any of the following holds:

1. `status === 'INSUFFICIENT_CALIBRATION_DATA'`;
2. `guarantee_status === 'unavailable'`;
3. `coverage_type === 'unavailable'`;
4. `upper_bound_m3` is `null`/`undefined`;
5. `upper_bound_m3` is a non-finite number.

Case 5 matters because JSON cannot carry `Infinity`: a consumer that rehydrates a stale payload must not print
`Infinity`. The unavailable branch also guarantees the string `m³` never appears, so no empty or malformed
interval can look like a real one.

---

## 4. Formatting correctness

* Bounds are rendered through `formatWater`, giving one decimal and the m³ unit for both lower and upper.
* The confidence level comes from `confidence_level`; when absent, the percentage is omitted rather than guessed.
* The prefix is `interval:` and both bounds are always shown together; a half-interval is never displayed.
* `fallback_reason` is passed through unchanged when present; the UI never invents a reason string.

---

## 5. Wording guarantees

Asserted by tests:

* the served interval text contains "no distribution-free finite-sample guarantee is claimed";
* the served interval text never contains "guaranteed";
* no rendered note contains "guaranteed to contain" or "probability";
* a nominal exchangeability claim omits the caveat (so the two states are visibly different).

---

## 6. Tests

`frontend/src/tests/ConformalInterval.test.tsx` — **22 tests**, covering: finite interval rendering, caveat
presence for served/uncertified/unverified statuses, caveat absence for nominal, missing confidence level, default
marginal wording, absence of probability language, null/missing/non-finite upper bounds, insufficient-calibration
state, `guarantee_status = unavailable` with numeric bounds, group-specific and pooled-fallback basis text, and the
`isIntervalUnavailable` truth table.

Full frontend suite: **119 passed in 13 files**, exit 0.

---

## 7. Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| F-01 | Medium | `unverified` (artifact unreadable → sample size unknown) rendered an interval with nominal wording and no caveat, because it was missing from `GUARANTEE_FREE_STATUSES`. This is the one degraded state a fallback deployment can reach, so the caveat matters most there. | **Fixed and tested** — status added to the set, regression test added, 119/119 pass, `tsc`/build/lint clean |
| F-02 | — | All other backend statuses mapped and asserted | Verified |
| F-03 | Info | `oxlint` reports two `react(only-export-components)` warnings for this file (constants exported beside the component) | Pre-existing pattern; not suppressed, not an error |

The fix is behavioural only: it adds a caveat to a degraded state and changes no styling, layout or wording of the
other states.
