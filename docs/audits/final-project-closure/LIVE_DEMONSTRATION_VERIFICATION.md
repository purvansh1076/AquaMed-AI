# AquaMediAI — Live Application & End-to-End Demonstration Verification

**Date:** 29 November 2026
**Branch:** `fix/submission-audit-2026-11-22`
**HEAD:** `54e743d2031c7b46f02a10ff8dcb93fa5992555f` (unchanged before and after this verification)
**Mode:** read-only operational verification of the running application. No source file, test, artifact, migration or presentation was modified. No staging, commit, push or branch operation was performed.

---

## 0. What this document is, and what it is not

This is the evidence record of the application **as actually executed in a browser and over HTTP** on the developer machine. It is deliberately separate from the automated-test evidence recorded in `TEST_AND_BUILD_RESULTS.md`.

Labels used throughout:

| Label | Meaning |
| :--- | :--- |
| **BROWSER-VERIFIED** | The behaviour was produced by driving the running React app in Chromium (clicking, typing, submitting, observing the rendered DOM and console). |
| **API-VERIFIED** | The behaviour was produced by calling the running FastAPI service over HTTP and inspecting the JSON response. |
| **AUTOMATED-ONLY** | Covered by pytest/Vitest only; not exercised live during this session. |
| **NOT VERIFIED** | Could not be exercised in this environment; reason stated. |

A workflow is never reported as working on the strength of a unit test alone.

---

## 1. Environment and startup procedure

### 1.1 Environment

| Item | Value |
| :--- | :--- |
| OS / shell | Windows 11, Git Bash (POSIX syntax) |
| Python | `backend/.venv` (existing virtualenv, preserved) |
| Node | `frontend/node_modules` (existing install, preserved) |
| Backend config | `backend/.env` — `APP_ENV=development`, `JWT_SECRET_KEY` set (52 chars), `DATABASE_URL=postgresql+psycopg2://…`, expert credential provisioned via `EXPERT_DEFAULT_EMAIL` / `EXPERT_DEFAULT_PASSWORD` (24 chars, **not** a shipped default) |
| Frontend config | `frontend/.env` — `VITE_API_BASE_URL=http://localhost:8000` (loopback only) |
| Model artifacts | `backend/data/models/{xgb_model.joblib, rf_model.joblib, encoders.joblib, evaluation_results.json}` |
| Database | PostgreSQL **not running** (no listener on 5432) |

No credential value was read into this document or into the chat. The expert password was injected into the login form by a temporary helper script that read it from `backend/.env` at run time; the value was never printed, echoed or logged.

### 1.2 Commands actually executed

Backend (documented command from `README.md` §8, without `--reload`):

```bash
cd backend
PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd frontend
npx vite --host 127.0.0.1 --port 5173
```

### 1.3 Startup results

Backend log (`/tmp/aqua_backend.log`):

```
app.ml.conformal_predictor | Loaded conformal provenance from ...\backend\data\models\evaluation_results.json:
    q_hat=45.6800 m3, n_cal=450, partition=val
INFO:     Started server process [5272]
app.main | AquaMediAI backend starting up (env=development)
WARNING  app.main | Database connection: FAILED — run 'alembic upgrade head' and ensure PostgreSQL is running.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

Frontend log:

```
VITE v8.3.0  ready in 578 ms
➜  Local:   http://127.0.0.1:5173/
```

| Startup check | Result |
| :--- | :--- |
| Model artifact loading | **OK** — XGBoost predictor initialised, conformal provenance read from `evaluation_results.json` (q_hat 45.68, n_cal 450, partition `val`) |
| Backend startup | **OK** — clean startup, no traceback |
| Frontend startup | **OK** — Vite ready, `/` returns HTML 200 |
| API health | **OK** — see §1.4 |
| Database connectivity | **FAILED (expected, non-fatal)** — `database` reported as `not_configured`; app degrades gracefully, startup continues with a warning |
| Frontend → backend connectivity | **OK** — browser fetched `http://localhost:8000/api/v1/health` and `/api/v1/auth/me` with 200 |
| Unexpected startup errors | **None** in normal operation |

### 1.4 Health and documentation endpoints (API-VERIFIED)

| Endpoint | HTTP |
| :--- | :--- |
| `GET /` | 200 |
| `GET /health` | 200 |
| `GET /api/v1/health` | 200 |
| `GET /api/v1/health/ready` | 200 |
| `GET /docs` (Swagger UI) | 200 |
| `GET /openapi.json` | 200 |

`GET /health` body:

```json
{"status":"healthy","service":"AquaMediAI API","version":"1.0.0",
 "environment":"development","pipeline":"available","database":"not_configured",
 "disclaimer":"All data is synthetically generated for academic purposes. No real farmer data is used."}
```

The database state is reported honestly (`not_configured`) rather than being hidden or faked.

### 1.5 Note on server restart during the session

To test the unavailable-backend state (§3.10) the backend process was stopped and then restarted. The first restart raced with a still-released port and the process exited with `WinError 10048`; the next attempt bound successfully (`/api/v1/health` → 200, serving PID 15952). This is an operator/timing artefact of the test, not an application defect, and is recorded here for completeness.

---

## 2. Roles tested

| Role | How the session was established | Result |
| :--- | :--- | :--- |
| **Farmer (guest)** | Clicked **Enter Farmer Portal** on `/` → `POST /api/v1/auth/guest-session` | **BROWSER-VERIFIED** — token issued, role `farmer_guest`, reduced 3-link navigation |
| **Agricultural Expert** | Submitted `/login` form with the environment-provisioned credential → `POST /api/v1/auth/expert/login` | **BROWSER-VERIFIED** — redirected to `/overview`, role `expert`, department shown, full 12-link expert sidebar |
| Invalid expert credential | Same endpoint with a wrong password | **API-VERIFIED** — HTTP 401 `"Invalid username/email or password. 4 attempt(s) remaining."`; a subsequent valid login returned 200 (rate-limiter counter reset correctly) |

No insecure default credential was created or used.

---

## 3. Farmer portal walkthrough (guest role)

| # | Step | Evidence | Status |
| :--- | :--- | :--- | :--- |
| 1 | Farmer login / entry | Welcome portal rendered; **Enter Farmer Portal** → `/farmer-portal`; guest token obtained (200) | BROWSER-VERIFIED |
| 2 | Farmer dashboard | `Check My Farm Water Need` page: farmer name, irrigation method, 8 crop choices, growth stage, soil, area, temperature, humidity, rainfall, actions | BROWSER-VERIFIED |
| 3 | Farmer profile / information | Name field defaults to `Ramesh Patil`; irrigation efficiency method listed (Furrow 60%, Drip 90%, Sprinkler 75%, Border 50%) | BROWSER-VERIFIED |
| 4 | Water-demand form | All inputs editable; crop/stage/soil driven by buttons and selects | BROWSER-VERIFIED |
| 5 | Input validation | Farm area `0` blocked by native constraint (`min=0.1`, `form.checkValidity() === false`), so no request is sent; server-side rejection verified separately with HTTP 422 `"Input should be less than or equal to 100"` for humidity 150 | BROWSER-VERIFIED + API-VERIFIED |
| 6 | Prediction generation | Clicked **Calculate My Water Need** → `POST /api/v1/predictions` 200 → result card appeared | BROWSER-VERIFIED |
| 7 | Prediction results | `37 m³ / day` (2 ha wheat, vegetative, loam, 26 °C, 55 % RH, 0 mm rain); equivalent depth `1.8 mm/day`; model label `XGBoost`; irrigation interval `8 days`; volume per irrigation `295.8 m³`; formula cross-check `48.6 m³` | BROWSER-VERIFIED |
| 8 | Water allocation display | `/farmer` ("My Water Sharing") shows per-farmer **Water Given / Water Needed / Water Available / Sharing Result** and a reason-code explanation. Empty state `No Water Plan Loaded` when no plan exists | BROWSER-VERIFIED (see D7 for reachability) |
| 9 | Historical information | "Past Advisory Records & Irrigation History" table. Two seeded rows (`REC-0941`, `REC-0812`) plus any row created in the current session (e.g. `REC-5871`, 37 m³). Rows are **not persisted** — a reload returns to the two seeded rows | BROWSER-VERIFIED |
| 10 | Error / unavailable handling | With the API stopped, submitting the form produced `Backend Disconnected — FastAPI backend is unavailable. Start the AquaMediAI backend (uvicorn app.main:app on port 8000) and try again.` and **no** fabricated result. After restart, the same form returned `37 m³/day` again | BROWSER-VERIFIED |
| 11 | Expert-only functionality blocked | Guest navigation exposes only 3 farmer links; forcing `/overview` redirected to `/login` without rendering the dashboard; clicking **Run Water Sharing Plan** produced `API Error — Access restricted to verified Agricultural Experts…` | BROWSER-VERIFIED |

**Important distinction:** the guest's own prediction path works, but the guest **cannot** generate a multi-farmer sharing plan (by design, HTTP 403). Consequently item 8 can only show live data for a plan that was produced in the same browser session by an expert (§4).

---

## 4. Expert Command Center walkthrough

| # | Step | Evidence | Status |
| :--- | :--- | :--- | :--- |
| 1 | Expert login | `/login` form → API 200 → `/overview`; stored role `expert`, email `expert@aquamedi.gov.in` | BROWSER-VERIFIED |
| 2 | Expert dashboard | "Water Distribution Dashboard" with `API Connected`, empty state `NO ACTIVE SCENARIO`, six pipeline stages `Idle` | BROWSER-VERIFIED |
| 3 | Prediction & allocation information | After a run: KPI cards `648.7 m³ available / 482.5 m³ demand / 579.0 m³ allocated (89.3 %) / 0.0 m³ deficit / 3 farmers`, allocation register table, pipeline strip `Demand 3 Models Run → Conflicts 2 Detected → GLOP Optimal → AGREED → 5 Codes → Verified H1-H3` | BROWSER-VERIFIED |
| 4 | Farmer-related management | No farmer CRUD exists in the product. The per-farmer water register (requested / allocated / deficit / reach / status) is the management view; it renders all participating farmers with filters and CSV export | BROWSER-VERIFIED (register only) |
| 5 | Conflict / dispute detection | `Water Dispute Mediation` page: `2 conflicts`, highest severity `Critical`, resource gap `0.0 m³`, window-overlap conflict with affected farmers and a written rationale (`09:00–14:00, 5h overlap`), high-crop-stress conflict with CSPS decomposition and the explicit disclaimer *"CSPS is a synthetic simulation indicator, not a direct physiological measurement"* | BROWSER-VERIFIED |
| 6 | Negotiation & resolution | `Negotiation Engine`: `AGREED`, `1 round` (max 5), `0 concessions`, BATNA protection table (BATNA utility / floor / negotiated utility / surplus), round timeline with Log-Nash objective and Jain index | BROWSER-VERIFIED |
| 7 | Scenario simulator | `/scenario`: 5 presets, 8 scenario types, farmer count 2–20, seed, model **locked** to XGBoost (disabled control), optional canal-supply override; run produced a live solved scenario | BROWSER-VERIFIED |
| 8 | Analytics | Dashboard KPIs, demand-vs-allocation chart, satisfaction distribution chart with 65 % acceptance reference line, SHAP contribution chart, report/agreement documents with CSV/print export | BROWSER-VERIFIED |
| 9 | Role-based restrictions | Sidebar appears only for an expert; farmer-guard redirects and the 403 message are enforced by the API, not only by hidden UI | BROWSER-VERIFIED |

### 4.1 Severe-scarcity UI run (preset "Severe Scarcity", 5 farmers, seed 101)

| Metric | Rendered value |
| :--- | :--- |
| Total available water | `606.9 m³` |
| Total predicted demand | `1,112.3 m³` |
| Total allocated water | `606.9 m³` (utilization 100.0 %) |
| Estimated deficit | `505.4 m³` |
| Affected farmers | `3 of 5` |
| Optimizer | `GLOP Optimal` |
| Negotiation | `NO FEASIBLE IMPROVEMENT` |
| Register example | FARM_0005 (rice, 9.0 ha): requested `537.4 m³`, allocated `169.3 m³`, deficit `368.1 m³`, `Shortage` |

---

## 5. Water allocation and optimisation — synthetic scenarios (API-VERIFIED)

All figures below are the **actual JSON returned by `POST /api/v1/scenarios/run`** (expert token, `n_farmers=5`, `seed=42`, `model=XGBoost`) plus two explicit supply-override runs. Units are m³.

| Scenario | Available | Demand | Allocated | Remaining | Util. | Jain | Avg. satisfaction | Unmet | Min-req feasible | Solver / method |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :--- |
| Normal water (generated supply) | 1531.44 | 1298.75 | 1531.44 | 0.00 | 100 % | 1.0000 | 1.0000 | 0.00 | yes | `optimal` / `lp_optimal` |
| Moderate shortage (generated) | 1007.06 | 1298.75 | 1007.06 | 0.00 | 100 % | 0.9064 | 0.8009 | 405.89 | yes | `optimal` / `lp_optimal` |
| Severe shortage (generated) | 687.46 | 1298.75 | 687.46 | 0.00 | 100 % | 0.8474 | 0.6025 | 640.75 | yes | `optimal` / `lp_optimal` |
| Normal + override 844.19 (65 % of demand) | 844.19 | 1298.75 | 844.19 | 0.00 | 100 % | 0.8729 | 0.7121 | 512.68 | yes | `optimal` / `lp_optimal` |
| Normal + override 389.62 (30 % of demand) | 389.62 | 1298.75 | 389.62 | 0.00 | 100 % | 0.5355 | 0.4194 | 938.59 | **no** | `relaxed` / `lp_relaxed` → final `optimal` / `negotiated` |

**Conservation and bounds (checked against the per-farmer arrays, not only the summary):**

| Scenario | Σ per-farmer allocation | Available | Σ ≤ available | Verification block |
| :--- | ---: | ---: | :---: | :--- |
| Normal | 1531.43 | 1531.44 | ✔ | `is_valid=true`, `total_water_ok`, `non_negative_ok`, `maximum_ok`, `no_nan_ok`, `all_farmers_present`, `violations=[]` |
| Moderate | 1007.05 | 1007.06 | ✔ | same, `violations=[]` |
| Severe | 687.46 | 687.46 | ✔ | same, `violations=[]` |
| 65 % override | 844.19 | 844.19 | ✔ | same, `violations=[]` |
| 30 % override | 389.62 | 389.62 | ✔ | same, `violations=[]` |

**Conflict detection per scenario:** 10 conflicts in the normal case (`canal_capacity_conflict`, `high_crop_stress`, `irrigation_window_overlap`); 11 in the two shortage cases, adding `resource_shortage`; 12 in the 30 % override case, adding `minimum_requirement_conflict`. Conflict count rises with scarcity exactly as the rule engine describes.

**Fallback behaviour:** the 30 % override is the only case where survival minimums are infeasible (`minimum_requirements_feasible=false`, `total_minimum_shortfall_m3=280.32`). The allocator degrades to the declared relaxed path (`solver_status=relaxed`, `allocation_method=lp_relaxed`), still conserves water, then the negotiation stage returns the final allocation as `negotiated/optimal` with Jain improving from 0.5355 to 0.6946. That is the documented graceful-degradation chain operating live.

**Fairness behaviour:** as supply tightens, Jain's index falls monotonically (1.0000 → 0.9064 → 0.8474) and average satisfaction falls (1.0000 → 0.8009 → 0.6025). In the severe case the large sugarcane plot (531.3 demand) receives exactly its survival floor 197.52 while small plots stay at maximum — i.e. the LP trades large-farmer satisfaction for minimum-requirement feasibility. This is consistent behaviour, not an error.

**Boundary of this claim:** these numbers demonstrate that the **software** enforces its stated constraints on synthetic data. They do **not** demonstrate real-world agronomic correctness, field-measured demand, or equity outcomes for any real canal command.

---

## 6. Prediction and calibration interface

### 6.1 Model output, units and area scaling (BROWSER-VERIFIED + API-VERIFIED)

| Path | Input | Output | FAO-56 reference | Divergence |
| :--- | :--- | ---: | ---: | ---: |
| Farmer portal | 2.0 ha wheat, vegetative, loam, 26 °C, 55 % RH, 0 mm | **37 m³/day** | 48.6 m³ | −23.9 % |
| Expert predictor | 2.5 ha wheat, vegetative, rabi, ET0 4.5, Kc 0.85 | **98.9 m³** | 136.6 m³ | −37.75 m³ (−27.63 %) |
| API `/predictions` | 2.0 ha wheat, ET0 4.2, Kc 0.85, ETc 3.57 | **71.11 m³** | 102.0 m³ | −30.3 % |

Units are consistently m³/day at the plot level; the farmer portal additionally shows an equivalent depth (mm/day) computed as demand ÷ (area × 10), which is dimensionally consistent (1 ha × 1 mm = 10 m³). The expert form echoes exactly the feature vector it sent, and both surfaces state that the FAO-56 figure is a deterministic physical reference, not measured delivery.

### 6.2 Interval bounds and calibration provenance (API-VERIFIED)

`POST /api/v1/predictions/conformal-interval` with `predicted_demand_m3=71.11`, `farm_area_ha=2.0`, `crop_type=wheat`, `growth_stage=vegetative` returns HTTP 200:

```json
{"predicted_demand_m3": 71.11, "confidence_level": 0.9,
 "lower_bound_m3": 16.29, "upper_bound_m3": 125.93, "interval_width_m3": 109.64,
 "calibration_sample_size": 450, "calibration_partition": "val",
 "provenance_source": "artifact",
 "calibration_selection_exposure": "val_split_used_for_model_selection",
 "threshold_units": "m3_absolute_residual",
 "interval_construction": "absolute_residual_x_area_scale",
 "area_scale_factor": 1.2, "coverage_type": "marginal", "calibration_source": "global",
 "status": "SUCCESS",
 "guarantee_status": "heuristic_area_scaled_no_finite_sample_guarantee",
 "group_conditional_guarantee": false}
```

A zero point prediction returns `[0.0, 54.82]` — lower bound clamped at zero, no `NaN`, no `Infinity`, no negative water.

The wording is honest: nominal 90 % **marginal** target, area-scaled construction outside strict split-conformal validity, calibration split also used for model selection, group-conditional coverage explicitly **not** guaranteed, and no distribution-free finite-sample guarantee claimed.

### 6.3 Display of intervals in the UI — **gap (D1)**

Across every browser session, the calibration note element `[data-testid="conformal-interval-note"]` was present **0 times** on `/predictions`, while the scenario prediction table rendered normally (3 rows, XGBoost, SHAP active). See D1 in §9.

### 6.4 Misleading-language review

No surface claimed a probability that a *single* prediction contains the truth. Interval language in the component is conditioned on `coverage_type` and always appends the "no distribution-free finite-sample guarantee" suffix for the heuristic statuses. Search results for guarantee/confidence wording on the running pages found the honest disclaimers only. Wording that remains over-strong for a research prototype is listed in §9 (D6) and is not, strictly, a calibration defect.

---

## 7. Browser and usability verification

| Area | Observation | Status |
| :--- | :--- | :--- |
| Navigation (guest) | 3-link farmer nav (My Water Sharing / Check My Farm Water Need / Water Sharing Scenario) + Portal Selection; no expert links | BROWSER-VERIFIED |
| Navigation (expert) | 12-link sidebar; breadcrumb updates; active item highlighted | BROWSER-VERIFIED |
| Sidebar collapse | Clicking **Collapse sidebar** reduces the rail to an icon-only strip (~72–80 px) and content expands; workspace chip shows `SCN` | BROWSER-VERIFIED |
| Desktop layout 1440×900 | Clean, no horizontal document overflow, all controls in view | BROWSER-VERIFIED |
| Laptop/projector 1366×768 | No overflow (`scrollWidth == innerWidth`), Logout reachable at x=1271 | BROWSER-VERIFIED |
| Mobile 390×844 | **Broken** — header content clipped (`⚡ E M`), Logout at x=875 (off-screen), horizontal scrollbar, single narrow card column. Not usable below ~1000 px | BROWSER-VERIFIED (defect D9) |
| Loading states | `Calculating…` on submit, animated pipeline stage screen during scenario run, session-rehydration spinner | BROWSER-VERIFIED |
| Empty states | `NO ACTIVE SCENARIO` dashboard, `No Multi-Agent Scenario Currently Loaded` predictions, `No Water Plan Loaded` farmer view | BROWSER-VERIFIED |
| Error messages | 403 RBAC message rendered on `/scenario` and `/farmer`; `Backend Disconnected` on API outage; 401 login error on the login form | BROWSER-VERIFIED |
| Console | Only two error classes observed, both intentional: `403 (Forbidden)` from the deliberate RBAC tests and `net::ERR_CONNECTION_REFUSED` from the deliberate outage test. No React warnings, no uncaught exceptions, no key/prop warnings | BROWSER-VERIFIED |
| Network failures | API outage produced the banner and no partial/corrupt result; recovery required no reload of the app | BROWSER-VERIFIED |
| Buttons/forms | All exercised controls responded; see D3 for form-submit clicks that land off-target when the layout is mid-reflow | BROWSER-VERIFIED |
| Role-specific navigation | Guest never sees expert items; expert sees all; guards enforce the API side | BROWSER-VERIFIED |
| Multilingual | Switching to हिन्दी translated the farmer view (`मेरा पानी वितरण`, `पानी की आवश्यकता`); residual untranslated fragments noted in D8 | BROWSER-VERIFIED |

---

## 8. Screenshots

Captured from the running app at `http://127.0.0.1:5173` (desktop 1440×900 unless noted). Stored in `docs/audits/final-project-closure/screenshots/`.

| File | Content |
| :--- | :--- |
| `01_expert_overview.png` | Expert dashboard after a live run: `LIVE SCENARIO SOLVED`, pipeline strip, KPI cards (648.7 / 482.5 / 579.0 / 0.0 / 3 farmers), allocation register |
| `02_farmer_water_sharing.png` | Farmer view for FARM_0001: Water Given `217.3 m³`, Water Needed `181.1 m³`, Available `648.7 m³`, `100 %`, "Why did I get this amount?" reasons |
| `03_allocation_constraints.png` | LP allocation page: `lp_optimal`, H1/H2/H3 `VERIFIED`, `NO NAN / INF`, demand-vs-allocation and satisfaction charts |
| `04_sidebar_collapsed.png` | Collapsed sidebar (icon rail) with content expanded |
| `05_mobile_390px.png` | 390×844 viewport showing the clipped header and broken narrow layout (defect D9) |

---

## 9. Defects and observations (documented, **not fixed**)

Reproduction steps assume both servers are running as in §1.2 and an expert session exists.

### D1 — Calibration interval is computed but never delivered or displayed (functional gap, medium)

- **Observed:** `/predictions` rendered the scenario table with `Total Predicted Water Demand: 181.1 m³` and **zero** `conformal-interval-note` elements. `POST /api/v1/predictions` and `POST /api/v1/scenarios/run` both return `"conformal_interval": null` for every farmer. The dedicated endpoint `POST /api/v1/predictions/conformal-interval` returns a correct, honest interval (§6.2).
- **Cause:** `PredictionResponse` (`backend/app/schemas/api_models.py:154-165`) does not declare a `conformal_interval` field, so FastAPI's `response_model` filters out the value that `prediction_to_dict()` sets (`backend/app/services/scenario_service.py:116`) from a `PredictionResult` that does carry it (`backend/app/ml/predictor.py:298`). The frontend renders the note only from scenario predictions (`frontend/src/pages/PredictionsPage.tsx:213`) and never calls the conformal endpoint.
- **Reproduction:** open `/predictions` with a loaded scenario → inspect DOM → `document.querySelectorAll('[data-testid=conformal-interval-note]').length === 0`; `POST /api/v1/predictions` with a valid expert/guest token → `conformal_interval: null`.
- **Impact:** the statistical-honesty work is reachable only through Swagger/curl, not through the demonstration UI. If a viva question targets prediction intervals, the presenter cannot show them in the app.
- **Not fixed** per the read-only instruction.

### D2 — Allocated water can exceed the farmer's stated need (presentation risk, medium)

- **Observed:** farmer card shows `Water Given To Me 217.3 m³` vs `Water Needed 181.1 m³` with `Need satisfied 100 %`; expert register shows `Requested 181.1` / `Allocated 217.3`. Same pattern for FARM_0002 (215.6 vs 179.6) and FARM_0003 (146.1 vs 121.8).
- **Cause (by design):** the per-farmer upper bound is `maximum_requirement_m3 = 1.2 × predicted_demand_m3`; the LP maximises utility up to that bound, so allocation may exceed the requested figure. Constraint H3 (`x_i ≤ max_i`) remains `VERIFIED`.
- **Reproduction:** run any ample-supply scenario and open `/farmer` or `/allocation`.
- **Impact:** for a farmer or examiner this reads like "you were given more water than you asked for", which invites a question the UI does not pre-empt. Either the bound or the label needs explaining in the demo narrative.

### D3 — Scenario results are memory-only; a refresh loses the run (operational risk, medium)

- **Observed:** opening `/overview` or `/predictions` as a full page load (direct URL, reload) shows the empty state even though a scenario was solved moments earlier in the same browser. Only in-app link navigation preserves the scenario.
- **Reproduction:** solve a scenario → press F5 → `/overview` shows `NO ACTIVE SCENARIO`.
- **Impact:** the demo must be driven through sidebar links; bookmarking or refreshing a page mid-demo resets the narrative to "no scenario".

### D4 — Three columns of the scenario prediction table are always empty (cosmetic)

- **Observed:** `FARM AREA (HA)`, `REFERENCE ETO`, `KC VALUE` render `—` for every farmer on `/predictions`.
- **Cause:** the table looks up `agent?.farm_area_hectares` / `et0_mm_per_day` / `kc_value` on the farmer agent object, while the agent payload exposes these under different keys.
- **Reproduction:** `/predictions` with a loaded scenario → inspect the table.

### D5 — Crop Health and Irrigation Advisory pages are entirely static (authenticity risk, medium)

- **Observed:** `/crop-health` (plots `PLOT-01…`, 2 optimal / 2 moderate / 2 critical) and `/irrigation-advisory` (ET0 5.4 mm/day, 29.4 °C, 48 % RH) present live-looking diagnostics. Neither page calls the API (`grep` for `api.`/`fetch(` in both files returns nothing) and neither carries a "demo/simulated data" badge, unlike the predictions and scenario pages.
- **Reproduction:** open `/crop-health`, change nothing, reload with the backend stopped — content is identical.
- **Impact:** an examiner asking "where does this moisture reading come from?" gets no defensible answer from the UI.

### D6 — Over-strong wording on generated documents (honesty risk, low–medium)

- **Observed:** the Reports page footer states *"Verified under Water Distribution Act & Agricultural Multi-Agent Consensus Protocol"*; the Welcome page lists *"Verified production XGBoost regressor"*; the farmer result card labels the model *"AI Model (Verified Production)"*.
- **Impact:** these phrases imply statutory/regulatory verification for what is a synthetic research prototype. The substantive disclaimers elsewhere are correct, so this is a wording risk rather than a false statistical claim.

### D7 — Farmer allocation screen is unreachable through the UI with live data (navigation gap, medium)

- **Observed:** the expert sidebar contains no link to `/farmer`; a guest who presses **Run Water Sharing Plan** receives HTTP 403. The populated farmer view is therefore reachable only by entering `/farmer` in the address bar during an expert session (and only without a reload, per D3).
- **Reproduction:** expert session → solve a scenario → inspect all anchors (`a[href="/farmer"]` → none) → guest session → click **Run Water Sharing Plan** → 403.
- **Impact:** the "farmer sees the fair outcome" beat of the demonstration needs a manual URL entry.

### D8 — Untranslated/residual strings in Hindi mode (cosmetic)

- **Observed:** in हिन्दी mode the farmer selector still reads `FARM_0001 • Stage: germination`, and the label renders `पानी का विवरण किसान के लिए::` (doubled colon).

### D9 — Layout breaks below ~1000 px (usability, medium)

- **Observed:** at 390×844 (and 430-wide) the header is clipped (`⚡ E M`), **Logout** sits at x=875 outside the viewport, and a horizontal scrollbar appears while the body shows a single narrow column. 1366×768 and 1440×900 are clean.
- **Reproduction:** DevTools/device emulation at 390 px width on `/allocation`.

### D10 — Cosmetic inconsistency in the pipeline strip (cosmetic)

- **Observed:** on the dashboard strip, `Multi-Agent Negotiation — AGREED` is rendered with the same amber warning icon used for `Conflict Detection — 2 Detected`, while its neighbours use green success ticks.

### Checked and **not** a defect (recorded to prevent mis-reporting)

- Farmer card showing both "Water was limited" and "Full water need met" is **coherent**: the reason codes come from the backend (`RESOURCE_SHORTAGE` at system level + `FULL_DEMAND_SATISFACTION` for that farmer) and only appear together in genuinely short scenarios. An ample-supply run renders `WATER_SURPLUS` → "Ample water supply" and no shortage card.
- Pressing **Calculate My Water Need** with area `0` appears to do nothing, but the input carries `min=0.1`, so the browser blocks submission with its native message before React runs. Server-side validation also rejects out-of-range values with a structured 422.
- Bars in the satisfaction chart looked ~50 % tall in one capture; the chart data is `satisfaction_ratio × 100 = 100` on a `[0,100]` domain, so this was the Recharts mount animation caught mid-flight. A later capture is correct.
- The collapsed sidebar first measured 260 px wide; that reading was taken during the CSS transition. The settled rail is ~72–80 px.

---

## 10. Features that could not be verified

| Feature | Why not verified |
| :--- | :--- |
| Database-backed expert accounts (`User` table lookup in `auth.py`) | PostgreSQL is not running (`database: not_configured`). Login used the environment-provisioned credential only. `SessionLocal` is referenced only in `auth.py`, so no other demo surface depends on the DB |
| Persistence of agreements / advisory history / scenario runs across sessions | No persistence layer is reachable without PostgreSQL; the farmer history table is seeded in the component and session rows are memory-only |
| Conformal interval rendered in the UI | Not reachable (§6.3, D1) — the endpoint is verified, the surface is not |
| Live weather / IMD / satellite feeds | Simulated by design; not applicable to a live check |
| IoT telemetry ingestion | Requires `IOT_API_KEY`; not configured, endpoint expected to be disabled — not exercised |
| Production/deployment configuration (non-dev build served over HTTPS, real CORS origin) | Out of scope for local demonstration verification; `npm run build` correctness is covered by `TEST_AND_BUILD_RESULTS.md` |
| Real-world agronomic validity of any allocation | Cannot be verified by definition — synthetic data, formula-generated targets, no measured farm-gate delivery |

---

## 11. API endpoints exercised in this session

| Method | Endpoint | Result |
| :--- | :--- | :--- |
| GET | `/`, `/health`, `/api/v1/health`, `/api/v1/health/ready`, `/docs`, `/openapi.json` | 200 |
| POST | `/api/v1/auth/guest-session` | 200 (farmer_guest token, 5 permissions) |
| GET | `/api/v1/auth/me` | 200 (guest: `is_authenticated=false`; expert: role `expert`) |
| POST | `/api/v1/auth/expert/login` | 401 wrong password (with attempts remaining) / 200 correct |
| POST | `/api/v1/auth/logout` | 200; token reuse afterwards → 401 `invalid_token` |
| POST | `/api/v1/predictions` | 200 (guest and expert); 422 for humidity 150; 401 without token |
| POST | `/api/v1/predictions/conformal-interval` | 200 (bounds + provenance + guarantee status) |
| POST | `/api/v1/scenarios/run` | 200 ×5 runs; 403 for guest |
| POST | `/api/v1/conflicts` | 403 for guest |
| POST | `/api/v1/allocations` | 403 for guest |
| POST | `/api/v1/negotiations` | 403 for guest |

---

## 12. Final Git and artifact integrity

| Check | Result |
| :--- | :--- |
| Branch | `fix/submission-audit-2026-11-22` — unchanged |
| HEAD | `54e743d2031c7b46f02a10ff8dcb93fa5992555f` — unchanged |
| Working-tree entries | 42 (28 modified + 14 untracked) — identical to the pre-session baseline; the only addition is this document and its screenshots inside the already-untracked `docs/audits/final-project-closure/` |
| Staged / committed / pushed | None |
| `git status -- backend/data` | empty |
| `xgb_model.joblib` | `0b320f0730fa4c57863a4435c40139fa433cd248cd2991f915a5a657efd97d56` — unchanged |
| `rf_model.joblib` | `84d37e0d80cf37aa058acaec4fef850c90a10f6c80000d260bebc14dadd11d75` — unchanged |
| `encoders.joblib` | `bdaa3f8e9332242e49d5feee737ada7d908ef89f8adcadce5d5cbaf1b9fa32dd` — unchanged |
| `evaluation_results.json` | `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d` — unchanged |
| College PowerPoint (`../AquaMediAI_Technical_Seminar.pptx`, `../PPT.pptx`) | untouched (mtime 26 Oct 2026, before this session) |
| `docs/AQUAMEDI_AI_TECHNICAL_SEMINAR.pptx` | untouched |
| Source / test / documentation edits | none |

Runtime side effects limited to: an expert JWT and a guest JWT issued to the browser, one extra rate-limiter failure counter (reset by the following successful login), and in-memory prediction/scenario results.

---

## 13. Feature-by-feature verdict

| Feature | Verdict | Basis |
| :--- | :--- | :--- |
| Backend startup, health, Swagger | **Verified working** | Browser + API |
| Frontend startup and routing | **Verified working** | Browser |
| Farmer guest entry | **Verified working** | Browser |
| Farmer dashboard / profile form | **Verified working** | Browser |
| Farmer prediction + result card | **Verified working** | Browser + API |
| Input validation (client + server) | **Verified working** | Browser + API |
| Farmer history table | **Partially verified** — renders seeded + session rows; not persisted | Browser |
| Farmer allocation view | **Partially verified** — renders correctly with live data, but only reachable by direct URL (D7) and shows allocated > requested (D2) | Browser |
| Farmer blocked from expert actions | **Verified working** | Browser + API |
| Expert login (+ invalid credential path) | **Verified working** | Browser + API |
| Expert dashboard and KPI cards | **Verified working** | Browser |
| Scenario simulator | **Verified working** | Browser + API |
| Conflict / dispute detection | **Verified working** | Browser + API |
| LP allocation with constraint verification | **Verified working** (software constraints on synthetic data) | Browser + API |
| Negotiation, BATNA audit, agreement | **Verified working** | Browser + API |
| SHAP explainability | **Verified working** | Browser |
| Reports / CSV / print views | **Verified working** | Browser |
| Graceful degradation under severe scarcity | **Verified working** (relaxed → negotiated) | API |
| Calibration interval endpoint | **Verified working** | API |
| Calibration interval **in the UI** | **Not verified / effectively absent** (D1) | Browser |
| Crop Health page | **Partially verified** — renders, but static demo data without a badge (D5) | Browser + source |
| Irrigation Advisory page | **Partially verified** — same (D5) | Browser + source |
| Multilingual UI | **Partially verified** — core strings translated, residuals in Hindi (D8) | Browser |
| Responsive layout | **Failed below ~1000 px** (D9); acceptable at 1366/1440 | Browser |
| Database-backed features | **Not verified** — PostgreSQL unavailable | — |
| Real-world agronomic accuracy | **Not verified** — out of scope for synthetic data | — |

---

## 14. Overall demonstration readiness

**Ready for a live academic demonstration — with three presenter workarounds and one honesty caveat.**

What works end to end, live, in one browser session: guest farmer entry and prediction, expert login, a full scenario solve (ML → conflicts → LP → negotiation → explainability → agreement/report), constraint verification displayed in the UI, correct RBAC in both directions, honest failure messaging when the backend is down, and clean consoles apart from the deliberately provoked 403s.

Presenter workarounds required:

1. **Navigate only through sidebar links** — a refresh or a typed URL discards the solved scenario (D3).
2. **Open `/farmer` by URL** during the expert session to show the farmer-facing allocation (D7), and be ready to explain why the farmer receives slightly more than they requested (D2).
3. **Do not click "Collapse sidebar" or resize to a phone width** on screen (D9).

Honesty caveats to state explicitly if challenged: the crop-health and irrigation-advisory pages are static demo data, not live telemetry (D5); the prediction interval is available through the API and its provenance is correct, but the current UI does not render it (D1); and the legal-sounding "Verified under Water Distribution Act" footer (D6) is descriptive copy, not statutory certification.

None of the defects above blocks the demonstration narrative. All are recorded with reproduction steps and left unfixed, as instructed.
