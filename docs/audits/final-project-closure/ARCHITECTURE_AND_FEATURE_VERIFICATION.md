# Architecture and Feature Verification

**Question:** which documented capabilities are actually implemented, which are implemented but unvalidated, which
are simulations, and which are future work?

---

## 1. Component inventory (verified in code)

| Component | Location | Evidence | Class |
|---|---|---|---|
| FastAPI application | `backend/app/main.py`, `app/api/*` | Routers mounted, OpenAPI served | **Fully implemented** |
| SQLAlchemy data layer | `backend/app/models/*`, `app/database.py` | ORM models incl. `User`, sessions | **Fully implemented** |
| Synthetic FAO-56 data generator | `app/ml/data_generator.py` | `generate_dataset(n_samples=3000)`, 8 scenarios, Kc table | **Fully implemented** |
| Feature engineering | `app/ml/feature_engineering.py` | 22 `ENGINEERED_FEATURE_COLS` | **Fully implemented** |
| XGBoost + RandomForest artifacts | `backend/data/models/*.joblib` | 22 features; RF and XGB both load | **Fully implemented** |
| Prediction pipeline | `app/ml/predictor.py` | Validation, shadow comparison, conformal attachment | **Fully implemented** |
| Empirical conformal intervals | `app/ml/conformal_predictor.py` | Area-scaled absolute residual, provenance metadata | **Fully implemented, empirically unvalidated** |
| Group-conditional conformal (research) | `app/ml/group_conformal.py` | Normalised scores; not wired to serving | **Prototype / research** |
| OR-Tools GLOP allocator | `app/allocation/lp_allocator.py` | `pywraplp.Solver.CreateSolver("GLOP")`, linearised fairness, fallback to proportional | **Fully implemented** |
| Fairness metrics | `app/fairness/*` | Jain index, Nash social welfare, MaxMin | **Fully implemented, empirically unvalidated** |
| Farmer digital twins | `app/agents/digital_twin.py` | `DigitalTwin`, negotiation state machine | **Fully implemented (simulation)** |
| Negotiation engine | `app/negotiation/negotiation_engine.py` | Rounds, concessions, BATNA protection, termination | **Fully implemented (simulation)** |
| Conflict detection | `app/conflict/detector.py` | `ConflictDetector` over scenario outputs | **Fully implemented** |
| Agronomy / FAO-56 service | `app/agronomy/*` | ET0 bounds, Kc, diagnostics, irrigation advisory | **Fully implemented** |
| Explainability | `app/explainability/*` | SHAP + allocation/negotiation explanations | **Fully implemented** |
| React farmer portal | `frontend/src/pages/Farmer*` | Guest session, simple-mode scenario, advisories | **Fully implemented** |
| Expert Command Center | `frontend/src/pages/*` | Scenario, allocation, conflicts, negotiation, reports | **Fully implemented** |
| Auth / RBAC | `app/api/auth.py`, `app/api/deps.py` | Token verification, role gates | **Fully implemented** |
| Scenario simulation | `app/api/scenario_routes.py`, `app/simulation/*` | 8 scenario types, seeded | **Fully implemented (simulation)** |
| IoT telemetry ingestion | `app/api/iot_routes.py` | Disabled unless `iot_api_key` set | **Prototype / disabled by default** |
| Spatial routes | `app/api/spatial_routes.py` | Parcel/geometry helpers | **Prototype** |
| Candidate v3 shadow | `app/ml/candidate_v3*` | Off by default (`enable_candidate_v3_shadow=False`) | **Prototype / shadow only** |

---

## 2. What the system does not do

* It does **not** autonomously allocate or release real water. The LP produces a decision-support allocation; no
  SCADA/sluice actuation exists.
* It does **not** ingest live canal telemetry by default; IoT ingestion requires an operator key and an external
  sender.
* It does **not** negotiate on behalf of real farmers; agents are simulated with configured utilities and BATNA.
* It does **not** predict against independently observed regional crop water use; the benchmark is synthetic
  FAO-56 output with parameterised regional distributions.
* It does **not** claim a certified interval; the served interval is empirically calibrated.

---

## 3. Integration review

| Integration | Verified |
|---|---|
| Frontend → `/predict` and `/predict/batch` | ✅ shared API service, timeout handling |
| Frontend → `/predictions/conformal-interval` | ✅ typed `ConformalInterval`, unavailable-state rendering |
| Scenario → prediction → allocation → conflict → negotiation | ✅ single seeded pipeline, consistent farmer sets |
| Allocation verification | ✅ `ConstraintVerificationResponse` (total, non-negativity, maxima, NaN, presence) |
| Expert vs farmer views | ✅ same backend, different permitted routes |
| Error paths | ✅ graceful API failure messaging, no blank screens |

`PredictionsPage` renders the point estimate and the conformal note together, so a point prediction can never be
displayed with a stale or fabricated interval.

---

## 4. Feature-status summary

| Class | Count | Examples |
|---|---|---|
| Fully implemented and exercised by tests | 18 | API, DB, ML pipeline, LP, fairness, negotiation, agronomy, UI, auth |
| Implemented but empirically unvalidated | 4 | Conformal intervals, fairness outcomes, allocation quality, negotiation convergence |
| Prototype / simulation only | 5 | Group conformal, IoT ingestion, spatial helpers, candidate v3 shadow, digital-twin economics |
| Future work | 4 | Four-way retraining, regional validation, fairness on real data, supervised pilot |

---

## 5. Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| A-01 | — | Documented components all exist in code | Verified |
| A-02 | — | No document claims autonomous real-world control | Verified |
| A-03 | Info | `group_conformal` is reachable only from tests | Documented as research component |
| A-04 | Info | IoT/spatial/candidate-v3 paths are dormant by configuration | Documented as prototype |

No architectural change was made in this review.
