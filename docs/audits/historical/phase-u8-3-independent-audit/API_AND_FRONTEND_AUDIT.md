# AquaMedi AI — API and Frontend Audit (U8.3)

**Document ID:** `API_AND_FRONTEND_AUDIT.md`
**Mode:** live `TestClient` probe against the real app plus independent test/type/build runs.
No source file was modified; the probe script lived in the system temp folder and was removed.

---

## 1. Route and Response Model

| Property | Value |
| :--- | :--- |
| Route | `POST /api/v1/predictions/conformal-interval` (`agronomy_routes.py`) |
| Mount | `app.include_router(agronomy_router, prefix="/api/v1")` (`main.py:140`) |
| Auth | `Depends(require_farmer_or_expert)` |
| Response model | none — `-> Dict[str, Any]` |
| Request model | `ConformalIntervalRequest` + `crop_type` |

---

## 2. Live Probe Results

### 2.1 Valid interval (guest JWT, real predictor)

```
STATUS: 200 | content-type: application/json
RAW: {"predicted_demand_m3":75.0,"point_prediction_m3":75.0,"confidence_level":0.9,
"is_critical_stage":true,"crop_type":"sugarcane","group_conditional_guarantee":false,
"calibration_sample_size":450,"calibration_partition":"val","provenance_source":"artifact",
"threshold_units":"m3_absolute_residual","interval_construction":"absolute_residual_x_area_scale",
"required_calibration_size":9,"area_scale_factor":1.04,
"method":"Split Conformal Prediction (Distribution-Free Finite-Sample Guarantee)",
"lower_bound_m3":27.49,"upper_bound_m3":122.51,"interval_width_m3":95.02,
"coverage_type":"marginal","calibration_source":"global","fallback_reason":null,
"status":"SUCCESS",
"guarantee_status":"heuristic_area_scaled_no_finite_sample_guarantee",
"interpretation":"Nominal 90% marginal target with a heteroscedastic area-scaled threshold
(global calibration, N=450; area scaling sits outside the strict split-conformal guarantee,
and group-conditional coverage is not guaranteed): … between 27.49 m³ and 122.51 m³."}
```

* Half-width `122.51 − 75.0 = 47.51 = 45.68 × 1.04` — area scale applied **once** ✅
* Provenance fully surfaced: `450`, `val`, `artifact`, `m3_absolute_residual` ✅

### 2.2 Insufficient calibration (`calibration_sample_size` forced to 4)

```
STATUS: 200
"lower_bound_m3":0.0,"upper_bound_m3":null,"interval_width_m3":null,
"coverage_type":"unavailable","status":"INSUFFICIENT_CALIBRATION_DATA",
"guarantee_status":"unavailable","fallback_reason":"INSUFFICIENT_CALIBRATION_DATA"
HAS_INFINITY_TOKEN: False   PARSES: True
```

No `Infinity`/`NaN` token; the body is valid JSON and `json.loads` succeeds ✅

### 2.3 Boundaries

| Case | Result |
| :--- | :--- |
| Expert-role token | 200 ✅ |
| Anonymous | 401 ✅ |
| Negative `predicted_demand_m3` | 422 ✅ |
| `farm_area_ha = 500` (out of [0.05,100]) | 422 ✅ |

### 2.4 Backward-compatible keys

`HEAD`'s payload keys (`predicted_demand_m3`, `lower_bound_m3`, `upper_bound_m3`,
`interval_width_m3`, `confidence_level`, `is_critical_stage`, `method`, `interpretation`)
are all still present. The response adds 15 keys; none was removed or retyped. ✅

---

## 3. FINDING F2 — Contradictory guarantee metadata (defect)

Every 200 response contains both:

```
"method":           "Split Conformal Prediction (Distribution-Free Finite-Sample Guarantee)"
"guarantee_status": "heuristic_area_scaled_no_finite_sample_guarantee"
```

The `method` string is inherited from `HEAD` and from `a76f410`, so U8.2 did not introduce
it — but U8.2 introduced `guarantee_status` specifically to stop overclaiming and left this
field asserting the opposite. Any consumer that reads `method` (the natural field for
"what does this interval mean?") is told a finite-sample guarantee is delivered, which
`CONFORMAL_STATISTICAL_AUDIT.md` §4 shows is false for the served model.

**Severity: high for claim integrity, zero runtime risk.** Fix is a one-line constant change
plus a docstring/comment update.

---

## 4. Frontend Review

### 4.1 Component

`frontend/src/components/predictions/ConformalIntervalNote.tsx` (new):

* `isIntervalUnavailable()` returns true for `status === INSUFFICIENT_CALIBRATION_DATA`,
  `guarantee_status === 'unavailable'`, `coverage_type === 'unavailable'`, a `null`/
  `undefined` upper bound, **or a non-finite upper bound**. Redundant by design.
* Unavailable state renders a single sentence and **no** m³ values.
* Finite state renders `(90% interval: L – U) <basis>` where basis is
  "Nominal marginal coverage under the calibration assumptions.",
  "Group-specific calibration; coverage depends on within-group exchangeability.", or
  "Using pooled/global calibration; group-specific coverage is not established."
* `marginal_fallback` is no longer collapsed into "marginal" (the pre-U8.2 defect).
* No individual-probability phrasing; the test asserts the words "probability" and
  "guaranteed to contain" never appear.

### 4.2 Types

`ConformalInterval` + unions (`ConformalCoverageType`, `ConformalStatus`,
`ConformalGuaranteeStatus`, `ConformalThresholdUnits`). `status` and `coverage_type` are
now narrowed from bare `string` to exact unions, so a backend rename would fail `tsc`.

### 4.3 Point prediction preserved

`PredictionsPage.tsx` still renders `formatWater(activePrediction.predicted_water_demand_m3)`
independently of the interval; an unavailable interval does not hide or alter the point
estimate. ✅

### 4.4 Test quality

18 tests in `ConformalInterval.test.tsx` (29 `expect` assertions): finite interval,
missing confidence level, missing `coverage_type`, no-probability-language guard, null
upper, missing upper, non-finite upper, insufficient status, `guarantee_status=unavailable`
with numeric bounds, group-specific, pooled fallback, fallback reason preserved, null and
undefined intervals, and a 4-case `isIntervalUnavailable` matrix.

They test the **rendered output** (`getByTestId` + `toHaveTextContent`) including `data-state`,
not merely that the component mounts. Coverage of the displayed behaviour is genuine.

**Gap:** the page-level integration (that `PredictionsPage` actually passes the interval to
the component) is not asserted; only `ScenarioPages.test.tsx`'s "renders heading" smoke test
covers the page. Neutral — the component is the unit that decides the display.

### 4.5 Not performed

No browser, visual or E2E verification. No screenshot review. The UI was assessed from
source, tests, `tsc` and a production build only.

---

## 5. API/Frontend Verdict

The nullable-interval handling, the unavailable state, the fallback wording and the typing
are all correct and genuinely tested. The one defect in this area is **F2**, a backend
metadata contradiction that the frontend does not display (so users are unaffected) but
API consumers are.
