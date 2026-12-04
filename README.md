# AquaMedi AI

> **Explainable AI Agricultural Water-Sharing Dispute Mediation & Decision-Support System**  
> *Third-Year B.Tech Computer Science & Engineering Final Project — Academic Research & Decision-Support Prototype*

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.119+-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18%2F19%20TypeScript-61DAFB.svg)](https://react.dev/)
[![XGBoost](https://img.shields.io/badge/XGBoost-v2.1+-EB5424.svg)](https://xgboost.readthedocs.io/)
[![Google OR-Tools](https://img.shields.io/badge/OR--Tools-GLOP%20LP-4285F4.svg)](https://developers.google.com/optimization)
[![SHAP](https://img.shields.io/badge/SHAP-TreeExplainer-red.svg)](https://shap.readthedocs.io/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## Academic & Scientific Disclosures (Read First)

- **Synthetic Data Grounding:** Operational training observations (3,000 samples) were generated synthetically using the standard **FAO-56 Penman-Monteith methodology** perturbed with controlled Gaussian noise. No physical in-situ IoT moisture probes or canal telemetry sensors were deployed.
- **ML Surrogate Role:** The XGBoost model serves as a high-speed computational surrogate ($R^2 = 0.9699$, $\text{MAE} = 18.63\text{ m}^3/\text{day}$) of complex soil-crop-water interactions to enable sub-second optimization loops.
- **Empirically Calibrated Uncertainty:** Conformal prediction intervals are calibrated on the validation split ($N=450$; $q_{\mathrm{hat}} = 45.68\ \mathrm{m^3}$ absolute residual, $q_{\mathrm{norm}} = 25.661$ area-normalized) and widened by the parcel-area factor $s(A) = 0.8 + 0.2 \cdot \mathrm{clip}(A, 0.5, 5.0)$, i.e. $1.0\times$ at $1\text{ ha}$, $1.2\times$ at $2\text{ ha}$ and $1.5\times$ at $3.5\text{ ha}$. They do **not** claim a formal distribution-free finite-sample guarantee, because the calibration split also performed early stopping and the area scaling lies outside the strict split-conformal construction. Two worked examples produced by the **current shipped model and its interval implementation** — for a $161.86\ \mathrm{m^3/\text{day}}$ point prediction — are $[116.18, 207.54]\ \mathrm{m^3/\text{day}}$ at $1\ \mathrm{ha}$ and $[93.34, 230.38]\ \mathrm{m^3/\text{day}}$ at $3.5\ \mathrm{ha}$. These are **illustrative examples for that specific input, not universal prediction intervals**: the bounds always depend on the point prediction and on the parcel area passed to the endpoint. The former example interval `[102.5, 221.2] m³/day` is obsolete — it assumed a constant `1.3×` factor that the implementation never had.
- **Decision-Support Scope:** AquaMedi AI is an **advisory decision-support platform** for irrigation extension officers and water management boards. It does not actuate physical electro-mechanical canal sluice gates.
- **Demonstration Pages:** Crop Health imagery and canopy stress records are displayed as static demonstration records to illustrate UI integration; no live satellite ingestion pipeline is connected.

---

## 1. Problem Statement

In semi-arid agrarian basins (such as Ahmednagar and the Godavari-Krishna canal commands of Maharashtra, India), seasonal water scarcity frequently precipitates severe disputes among upstream and downstream farmers. Traditional rotational rationing (Warabandi) suffers from:
1. **Asymmetric Inequity:** Head-reach farmers often over-extract canal water, leaving tail-end farmers with acute moisture deficits and crop failure.
2. **Rigid Inflexibility:** Fixed administrative schedules fail to account for differing crop growth stages, variable soil water-holding capacities, or localized heatwaves.
3. **Black-Box Decision-Making:** Farmers receive arbitrated rationing decisions without transparent explanations, breeding distrust and non-compliance.

---

## 2. Proposed Solution: The AquaMedi AI Pipeline

AquaMedi AI introduces a transparent, three-tier computational intelligence pipeline:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AQUAMEDI AI PIPELINE                              │
├─────────────────────────────────────────────────────────────────────────────┤
│  1. Machine Learning Demand Inference (XGBoost Regressor)                  │
│     Predicts parcel-scale water demand (m³/day) across 22 agronomic inputs. │
│     Wrapped in 90% empirical split-conformal prediction intervals.          │
│     Decomposed via SHAP TreeExplainer for additive feature attribution.     │
│                                      ▼                                      │
│  2. Constrained Resource Optimization (Google OR-Tools GLOP)                │
│     Solves Linear Programming water allocation balancing supply, canal      │
│     capacities (H1), non-negativity (H2), and crop survival minimums (H3).  │
│     Maximizes allocation equity (Jain's Fairness Index & Gini Coefficient). │
│                                      ▼                                      │
│  3. Multi-Agent Dispute Mediation (Game-Theoretic Negotiation)              │
│     Instantiates autonomous Farmer Digital Twin Agents with BATNA bounds.   │
│     Executes Monotonic Concession Protocol converging to Pareto agreements. │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Key System Capabilities

### A. Frictionless Farmer Portal (Non-Technical Access)
- **1-Click Guest Access:** Farmers access the portal immediately without passwords or complex registration.
- **Plain-Language Advisory:** Translates complex cubic-meter allocations into practical badges (*"Sufficient Water Available"*, *"Recommended Run Time: 4 Hours"*).
- **Multilingual Support:** Localized in **English**, **Hindi**, **Gujarati**, and native **Marathi** (`mr`).
- **Custom Farm Calculator:** Interactive form allowing farmers to test irrigation requirements under custom weather and soil conditions.

### B. Agricultural Expert Command Center (Authenticated)
- **Role-Based Access Control (RBAC):** Cryptographically secured with PBKDF2-HMAC-SHA256 password hashing and JWT sessions.
- **Linear Programming Allocation Dashboard:** Visualizes aggregate demand vs. canal capacity, supply deficit percentage, and constraint verification grids.
- **Fairness Trajectory Monitoring:** Live charts tracking Jain's Fairness Index and Gini coefficient convergence across negotiation rounds.
- **TreeSHAP Explainability Waterfall:** Decomposes the statistical contribution of each agronomic feature relative to the baseline ($214.18\text{ m}^3$).

### C. Live Component Boundaries
| Interface Page | Underlying Technology | Nature of Output |
|---|---|---|
| **Custom Farm Predictor** (`/predictions`) | XGBoost Regressor (`xgb_model.joblib`) | **Live ML Inference** |
| **Conformal Interval** (`/predictions`) | Split Conformal Calibration ($q_{\mathrm{hat}} = 45.68\text{ m}^3$ absolute residual; $q_{\mathrm{norm}} = 25.661$ area-normalized) | **Empirical Uncertainty** |
| **Feature Waterfall** (`/explainability`) | SHAP TreeExplainer ($E[f(X)] = 214.18\text{ m}^3$) | **Feature Attribution** |
| **Irrigation Advisory** (`/irrigation-advisory`) | FAO-56 Penman-Monteith ($ET_c = ET_0 \times K_c$) | **Deterministic Formula** |
| **Crop Health** (`/crop-health`) | Agronomic Reference Datasets | **Static Demonstration** |
| **Water Allocation** (`/allocation`) | Google OR-Tools GLOP | **Linear Programming (LP)** |
| **Dispute Negotiation** (`/negotiation`) | Monotonic Concession Protocol | **Multi-Agent Game Theory** |

---

## 4. Machine Learning & Statistical Modeling

### Model Specifications
- **Algorithm:** Extreme Gradient Boosted Decision Tree Regressor (`xgboost.XGBRegressor`).
- **Hyperparameters:** `n_estimators=300`, `learning_rate=0.05`, `max_depth=6`, `subsample=0.8`, `colsample_bytree=0.8`, `reg_alpha=0.1`, `reg_lambda=1.0`, `early_stopping_rounds=20`.
- **Booster Structure:** The serialized booster (`xgb_model.joblib`, 576 KB) contains **141 compiled decision trees**; early stopping terminated training after validation loss converged at **`best_iteration = 120`**. Default inference evaluates the optimal 121 trees.
- **Evaluation Metrics (Held-Out Test Set, $N=451$):**
  - **$R^2 = 0.9699$** (96.99% variance explained)
  - **$\text{MAE} = 18.63\text{ m}^3/\text{day}$**
  - **$\text{RMSE} = 29.27\text{ m}^3/\text{day}$**
- **Inference Latency:** Raw C-level tree traversal executes in **~0.33 ms** (end-to-end Python validation, feature engineering, and interval pipeline: **~9 ms**).
- **Model-Selection Policy:** candidates are ranked on the **validation** split only (`trainer.select_best_model`), and the test split is evaluated once *after* the winner is locked. On the shipped artifacts the validation-selected model is Random Forest (val MAE $17.79$ vs XGBoost $18.82$; test MAE $17.49$ vs $18.63$). The test split therefore never influences selection, and `evaluation_results.json → selection` records the criterion, both validation scores, and the deployed model.
- **Runtime Deployment Rationale:** the deployed model is XGBoost, an **engineering** choice rather than an accuracy claim. Random Forest needs a 16.34 MB artifact (28× larger) and lacks native TreeSHAP. XGBoost was selected for production because of its 576 KB footprint, sub-millisecond C inference, regularized handling of drought scarcity residuals, and native TreeSHAP integration; its conformal thresholds ($q_{\mathrm{hat}} = 45.68$, $q_{\mathrm{norm}} = 25.661$) are XGBoost-calibrated and are not valid for the Random Forest benchmark.

### The 22-Dimensional Feature Space
1. **Base Agronomic (13):** `farm_area_hectares`, `et0_mm_per_day`, `kc_value`, `etc_mm_per_day`, `soil_whc_mm_per_m`, `preferred_start_hour`, `irrigation_window_hours`, `flexibility_score`, `urgency_score`, `crop_stress_index`, `temperature_celsius`, `humidity_percent`, `rainfall_mm`.
2. **Encoded Categoricals (4):**
   - `crop_type` (One-Hot Encoded, **8 crops**): Cotton, Groundnut, Maize, Rice, Soybean, Sugarcane, Sunflower, Wheat.
   - `soil_type` (One-Hot Encoded, **5 soils**): Clay, Clay-Loam, Loam, Sandy, Silt.
   - `growth_stage` (Ordinal Encoded, **5 stages**): Germination (0), Vegetative (1), Flowering (2), Maturity (3), Harvest (4).
   - `season` (One-Hot Encoded, **3 seasons**): Kharif, Rabi, Zaid.
3. **Engineered Domain Interactions (5):**
   - `area_x_etc`: Direct volumetric demand scaling ($ha \times mm \propto m^3$).
   - `urgency_x_stress`: Non-linear compound index of imminent crop wilting risk.
   - `et0_x_kc`: Explicit physical crop evapotranspiration forcing.
   - `rain_deficit`: $\max(0, etc - rainfall)$ isolating unmet atmospheric demand.
   - `flexibility_window`: Flexibility score $\times$ available delivery window length.

---

## 5. Technology Stack

| Layer | Technologies | Purpose |
|---|---|---|
| **Backend Framework** | FastAPI (0.119+), Uvicorn | High-performance asynchronous REST API |
| **Machine Learning** | XGBoost 2.1+, scikit-learn, joblib | Production demand regression and fitted encoders |
| **Explainability** | SHAP (`shap.TreeExplainer`) | Additive Shapley feature attribution |
| **Optimization** | Google OR-Tools (GLOP Solver), SciPy | Constrained Linear Programming water allocation |
| **Authentication & RBAC** | PBKDF2-HMAC-SHA256, PyJWT (HS256) | Salted password hashing, JWT bearer tokens, brute-force limits |
| **Data & Validation** | Pydantic v2, Pandas, NumPy | Schema enforcement and matrix transformation |
| **Database & ORM** | SQLAlchemy 2, PostgreSQL (Optional) | Relational persistence for agreements and audit logs |
| **Frontend Framework** | React 18/19, TypeScript 5, Vite 8 | Component architecture and fast client builds |
| **Styling & UI** | CSS3 Design Tokens (`ai-enhancements.css`) | Institutional government aesthetic, responsive layout |
| **Data Visualization** | Recharts, Lucide React | Allocation charts, SHAP waterfalls, fairness trajectories |
| **Testing** | pytest, pytest-asyncio, Vitest | Backend unit/RBAC tests and frontend UI test suites |

---

## 6. Repository Structure

```text
AquaMed-AI/
├── README.md                                  # Primary Project Documentation
├── LICENSE                                    # MIT Open-Source License
├── requirements.txt                           # Root Python dependencies proxy
├── docker-compose.yml                         # Containerized database & backend config
├── render.yaml                                # Cloud deployment blueprint
│
├── backend/                                   # FastAPI Backend Application
│   ├── app/
│   │   ├── main.py                            # FastAPI entry point & CORS configuration
│   │   ├── config.py                          # Environment settings & JWT parameters
│   │   ├── api/                               # REST endpoints (/predictions, /allocations, /auth)
│   │   ├── ml/                                # XGBoost predictor, feature pipeline, FAO-56
│   │   ├── allocation/                        # Google OR-Tools GLOP solver implementation
│   │   ├── negotiation/                       # Multi-agent negotiation engine & MCP protocol
│   │   ├── explainability/                    # SHAP TreeExplainer integration
│   │   ├── conflict/                          # Deficit detection & classification rules
│   │   └── models/                            # SQLAlchemy ORM models (User, Agreement)
│   ├── data/
│   │   ├── models/                            # Persisted artifacts (xgb_model.joblib, encoders.joblib)
│   │   ├── processed/                         # Processed synthetic dataset (water_demand_dataset.csv)
│   │   └── raw/                               # NASA POWER API benchmarks (research data)
│   ├── tests/                                 # Pytest test suite (unit, RBAC, conformal)
│   └── requirements.txt                       # Backend Python dependencies
│
├── frontend/                                  # React + TypeScript + Vite Application
│   ├── src/
│   │   ├── components/                        # CustomFarmPredictor, ConformalIntervalNote
│   │   ├── pages/                             # FarmerPortal, Allocation, Negotiation, Reports
│   │   ├── layouts/                           # MainLayout with institutional navigation
│   │   ├── styles/                            # ai-enhancements.css (Institutional design system)
│   │   └── tests/                             # Vitest test suite (Conformal, Scenarios, Auth)
│   ├── package.json                           # Frontend package dependencies
│   └── vite.config.ts                         # Vite build & proxy settings
│
├── scripts/                                   # Automation & verification scripts
│   └── generate_seminar_presentation.py       # Technical presentation generator
│
└── docs/                                      # Master Documentation Directory
    ├── README.md                              # Complete Documentation Hub & Index
    ├── audits/
    │   ├── final-project-closure/             # Authoritative viva guide, fact-check & audits
    │   └── historical/                        # Phase-by-phase development history (Phases E through U8)
    ├── ml/                                    # Model Card, validation reports, dataset provenance
    ├── architecture/                          # Master architecture, LP math, API specs, setup
    ├── project/                               # Project report, viva questions, speaker notes
    └── screenshots/                           # UI review captures and verification proof
```

---

## 7. Installation & Local Setup

### Prerequisites
- **Python:** 3.11 or 3.12
- **Node.js:** 20+ or 24+ (with `npm`)
- **Git:** 2.40+
- **PostgreSQL:** Optional (in-memory execution works out of the box without a database)

---

### Step 1: Clone the Repository
```powershell
git clone https://github.com/purvansh1076/AquaMed-AI.git
cd AquaMed-AI
```

---

### Step 2: Backend Setup (Terminal 1)
```powershell
cd backend

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Create environment configuration
Copy-Item .env.example .env

# Start FastAPI server on port 8000
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
*API Swagger Documentation will be live at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)*

---

### Step 3: Frontend Setup (Terminal 2)
```powershell
cd frontend

# Install dependencies
npm install

# Create environment configuration
Copy-Item .env.example .env

# Start Vite development server
npm run dev
```
*Frontend application will be live at [http://localhost:5173](http://localhost:5173)*

---

## 8. Automated Testing & Quality Assurance

### Run Frontend Tests & Production Build
```powershell
cd frontend

# Execute complete Vitest test suite
npm test

# Run TypeScript compilation and production build
npm run build
```
- **Vitest Suite:** 119 passing tests covering form validation, conformal intervals, multilingual rendering, and scenario workflows.
- **Production Build:** Passes in ~1.5s with **zero TypeScript errors**.

### Run Backend Test Suite
```powershell
cd backend
python -m pytest tests/ --tb=short
```
- **Pytest Suite:** 1,026 passing tests covering XGBoost inference, model-selection policy (no test-set leakage), shipped-artifact loader calibration, conformal calibration provenance, RBAC authorization, and Google OR-Tools optimization constraints.

---

## 9. Documentation Index for Examiners

| Examiner Interest | Recommended Starting Document |
|---|---|
| **Viva Defense Preparation** | [FINAL_ML_VIVA_AND_DEMONSTRATION_GUIDE.md](docs/audits/final-project-closure/FINAL_ML_VIVA_AND_DEMONSTRATION_GUIDE.md) |
| **Independent ML Fact-Check** | [FINAL_VIVA_GUIDE_FACT_CHECK.md](docs/audits/final-project-closure/FINAL_VIVA_GUIDE_FACT_CHECK.md) |
| **Model Verification Evidence** | [ACTUAL_ML_MODEL_VERIFICATION_AND_IMPLEMENTATION.md](docs/audits/final-project-closure/ACTUAL_ML_MODEL_VERIFICATION_AND_IMPLEMENTATION.md) |
| **ML Model Card & Ethics** | [AQUAMEDI_AI_MODEL_CARD.md](docs/ml/AQUAMEDI_AI_MODEL_CARD.md) |
| **System Architecture & LP Math** | [AQUAMEDI_AI_MASTER_ARCHITECTURE.md](docs/architecture/AQUAMEDI_AI_MASTER_ARCHITECTURE.md) |
| **Final Academic Project Report** | [FINAL_PROJECT_REPORT.md](docs/project/FINAL_PROJECT_REPORT.md) |
| **Complete Documentation Hub** | [docs/README.md](docs/README.md) |

---

## 10. Current Limitations & Future Scope

### Current Limitations
1. **Synthetic Training Grounding:** The model is trained on 3,000 synthetic observations grounded in FAO-56 rather than empirical IoT telemetry from individual Indian farms.
2. **Advisory Decision Support:** The software provides human-in-the-loop recommendations; it does not directly actuate canal sluice gates.
3. **Empirical Conformal Bounds:** Conformal prediction intervals are empirically calibrated (~90.24% marginal coverage) and do not claim distribution-free finite-sample guarantees.
4. **Static Crop Health:** Optical/radar satellite canopy processing is represented by static demonstration records.

### Future Scope
1. **Empirical IoT Telemetry:** Partner with regional agricultural universities (e.g., MPKV Rahuri) to ingest multi-season soil moisture capacitance probe and Doppler canal flowmeter data.
2. **Transfer Learning Adaptability:** Develop pre-trained tree embeddings and fine-tuning pipelines to adapt the model to new canal command basins without retraining from scratch.
3. **Live Satellite Pipeline:** Ingest Sentinel-2 multispectral imagery for real-time NDVI canopy segmentation and localized crop stress mapping.
4. **Multi-Reservoir Network Scaling:** Extend OR-Tools linear programming models to support interconnected multi-dam cascaded river basins.

---

## 11. Project Attribution & License

- **Project:** AquaMedi AI — Multi-Agent Decision-Support System for Agrarian Water Allocation
- **Academic Milestone:** Third-Year B.Tech Computer Science & Engineering Final Project
- **License:** [MIT License](LICENSE)
