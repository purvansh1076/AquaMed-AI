# AquaMedi AI — Machine Learning Model Card: XGBoost Irrigation Regressor

| Field | Value |
|---|---|
| **Document ID** | `AQUAMEDI-MC-2026-V1` |
| **Conforms To** | Mitchell et al. (2019) *Model Cards for Model Reporting* |
| **Model Name** | `AquaMedi-XGBoost-NIR-v1.0` |
| **Artifact Path** | `backend/data/models/xgb_model.joblib` |
| **Date of Release** | November 7, 2026 |
| **License** | Open Academic Demonstration License |
| **Maintainer** | AquaMedi AI Machine Learning Research Team |

---

## 1. Model Details

* **Model Type:** Extreme Gradient Boosted Decision Tree Regressor (`xgboost.XGBRegressor`).
* **Framework:** XGBoost 2.x / Scikit-Learn 1.6+ / Joblib Serialization.
* **Input Dimension:** Ordered 22-dimensional real-valued vector $\mathbf{x} \in \mathbb{R}^{22}$ — 17 base agronomic features plus 5 engineered interaction terms. The exact column order is recorded in `evaluation_results.json` → `dataset.feature_columns`.
* **Target Variable:** Net Crop Evapotranspiration Volume ($\text{NIR}_{\text{vol}}$, $\eta = 1.0$) in cubic meters per day ($\text{m}^3/\text{day}$).
* **Hyperparameters** (read back from the shipped `xgb_model.joblib`):
  * `n_estimators = 300` (with `early_stopping_rounds = 20`; retained `best_iteration = 120`)
  * `max_depth = 6`
  * `learning_rate = 0.05`
  * `subsample = 0.80`
  * `colsample_bytree = 0.80`
  * `reg_alpha = 0.1` (L1)
  * `reg_lambda = 1.0` (L2)
* **Serialization & Unpickling Notes:** Deserialization under Python 3.12 requires in-memory restoration of `base_score = 214.17618` via `booster.set_param('base_score', 214.17618)` in `trainer.py:load_model()` to prevent Python wrapper parameter drop.

---

## 2. Intended Use

### 2.1 Primary Intended Uses
* Decision-support calculation of parcel-scale net crop water evapotranspiration for agricultural extension officers and farmers.
* Upstream input to linear programming canal allocation models (Google OR-Tools GLOP).
* Academic demonstration of empirically calibrated uncertainty quantification (not a distribution-free guarantee) in environmental modeling.

### 2.2 Primary Intended Users
* Agricultural scientists, irrigation engineers, canal water resource managers, and academic seminar evaluators.
* Cultivators seeking advisory insights on crop moisture deficits and seasonal water demand.

### 2.3 Out-of-Scope & Prohibited Use Cases
* **Autonomous Physical Dam / Sluice Gate Control:** The model must NOT be coupled directly to electro-mechanical canal gates without a certified human-in-the-loop professional engineer.
* **Non-Semi-Arid Basins:** Applying this model to tropical rainforest, alpine, or coastal mangrove agriculture without domain recalibration.
* **Commercial Litigious Billing:** Sole reliance on model predictions for legal water extraction billing without secondary in-situ acoustic/flowmeter verification.

---

## 3. Factors, Features & Subgroups

### 3.1 Input Feature Space
The shipped model consumes 22 ordered features (verified: `n_features_in_ = 22`). Base agronomic inputs come first, then the engineered terms.

| # | Column | Meaning |
|:---:|:---|:---|
| 0 | `farm_area_hectares` | Farm parcel surface area (ha) |
| 1 | `et0_mm_per_day` | FAO-56 Penman-Monteith reference evapotranspiration |
| 2 | `kc_value` | Stage-specific crop coefficient ($K_c$) |
| 3 | `etc_mm_per_day` | Crop evapotranspiration, $ET_0 \times K_c$ |
| 4 | `soil_whc_mm_per_m` | Soil water-holding capacity |
| 5 | `preferred_start_hour` | Farmer's preferred irrigation start hour |
| 6 | `irrigation_window_hours` | Length of the available irrigation window |
| 7 | `flexibility_score` | Scheduling flexibility of the farmer |
| 8 | `urgency_score` | Urgency weighting used by the allocator |
| 9 | `crop_stress_index` | Composite crop water-stress indicator |
| 10 | `temperature_celsius` | Ambient daily mean air temperature |
| 11 | `humidity_percent` | Atmospheric relative humidity |
| 12 | `rainfall_mm` | 24-hour recorded precipitation |
| 13 | `crop_type_encoded` | Ordinal crop identifier |
| 14 | `soil_type_encoded` | Ordinal soil-class identifier |
| 15 | `growth_stage_encoded` | Ordinal growth-stage identifier |
| 16 | `season_encoded` | Ordinal season identifier |
| 17 | `area_x_etc` | Engineered: area × crop evapotranspiration |
| 18 | `urgency_x_stress` | Engineered: urgency × stress index |
| 19 | `et0_x_kc` | Engineered: $ET_0 \times K_c$ |
| 20 | `rain_deficit` | Engineered: unmet atmospheric water demand |
| 21 | `flexibility_window` | Engineered: flexibility × window length |

---

## 4. Metrics & Evaluation Methodology

### 4.1 Evaluation Criteria
* **$R^2$ Score (Coefficient of Determination):** Target $\ge 0.9500$.
* **Mean Absolute Error (MAE):** Measured in physical volumetric units ($\text{m}^3/\text{day}$). Target $\le 25.0\text{ m}^3$.
* **Root Mean Squared Error (RMSE):** Target $\le 35.0\text{ m}^3$.
* **Conformal Empirical Coverage ($1 - \alpha = 0.90$):** Target $\ge 90.00\%$.

### 4.2 Held-Out Test Evaluation Results ($N=451$)
$$\begin{aligned}
R^2 &= 0.96994999 \approx \mathbf{0.9699} \\
\text{MAE} &= 18.631269\text{ m}^3 \approx \mathbf{18.6313\text{ m}^3} \\
\text{RMSE} &= 29.266090\text{ m}^3 \approx \mathbf{29.2661\text{ m}^3} \\
\text{Empirical coverage (unscaled)} &= \frac{407}{451} = \mathbf{90.24\%} \\
\text{Empirical coverage (area-scaled, served)} &= \frac{439}{451} = \mathbf{97.34\%}
\end{aligned}$$

---

## 5. Training, Calibration & Evaluation Data

* **Total Dataset Size:** $N = 3,000$ records (as recorded in `backend/data/models/evaluation_results.json` → `dataset.n_total`, and reproduced exactly by `SyntheticDataGenerator(seed=42).generate_dataset(n_samples=3000)`).
  * *Correction (Phase U8.4):* earlier revisions of this card stated $N = 3,601$ with a $N = 2,700$ training partition. No artifact in the repository contains 3,601 or 3,600 records; every shipped evaluation artifact records `n_total = 3000`. The 3,601 figure equals $2{,}700 + 450 + 451$, i.e. a description of a 3,600-record run that is not present in any artifact, so it is treated as **unreconciled** and replaced by the artifact value. See `docs/audits/phase-u8-4-statistical-honesty-remediation/DATASET_COUNT_RECONCILIATION.md`.
* **Data Provenance:** Calibrated semi-arid agricultural simulation benchmark derived from FAO-56 Penman-Monteith formulas parameterized with historical meteorological and soil distributions from the Godavari Basin (Maharashtra, India), augmented with 10% stochastic gaussian field noise.
* **Three-Way Partition (as recorded in the artifact):**
  * Training Partition: $N = 2,099$ records ($69.97\%$)
  * Calibration Partition: $N = 450$ records ($15.00\%$)
  * Held-Out Evaluation Partition: $N = 451$ records ($15.03\%$)
* **Data Leakage Elimination:** `StandardScaler` / target encoders fitted strictly on the $N=2,099$ training records.
* **Partition Independence — NOT satisfied for the XGBoost calibration set:** `trainer.train_xgboost` passes `(X_val, y_val)` as `eval_set` with `early_stopping_rounds = 20`, so the calibration partition also chose the retained boosting iteration (`best_iteration`). The $N=450$ residuals used for the conformal threshold are therefore *selection-contaminated*, and the exchangeability premise underlying split conformal prediction does not hold for the served model. A statistically sound configuration needs four disjoint partitions (train / model-selection / untouched calibration / final test); that requires retraining and is out of scope for this remediation.

---

## 6. Uncertainty Quantification & Conformal Calibration

* **Framework:** Split-conformal-style interval construction with **empirical** calibration. This is not a certified conformal guarantee.
* **Calibration Set Non-Conformity Threshold:** the artifact records $\hat{q} = \mathbf{45.68\text{ m}^3}$ at level $1 - \alpha = 0.90$ (`conformal.q_hat_m3`). Recomputing the exact 406th smallest absolute XGBoost residual on the $N=450$ validation split gives $44.583988\text{ m}^3$; the interpolated quantile at $k/n = 406/450$ gives $44.676646\text{ m}^3$, i.e. $44.68$ at two decimals. The recorded `45.68` is a leading-digit transcription error of `44.68` and is retained unchanged (it is the conservative direction: 90.24% vs 90.02% unscaled test coverage). See `THRESHOLD_RECONCILIATION.md`.
* **Heteroscedastic Parcel Area Scaling:**
  $$s(A) = 0.8 + 0.2 \times \min(5.0, \max(0.5, A))$$
* **Statistical status — no guarantee claimed:** the served interval multiplies the threshold by $s(A)$, which is outside the strict split-conformal construction, and its calibration split also performed model selection. `guarantee_status` therefore reports `heuristic_area_scaled_no_finite_sample_guarantee`. **No distribution-free finite-sample coverage guarantee is asserted**, and the interval must not be presented as one. Empirically, the area-scaled interval covers 97.34% of the 451 held-out test records (unscaled: 90.24%), consistent with a deliberately conservative margin rather than a certified bound.
* **Threshold/model pairing:** `q_norm_m3 = 25.661` reproduces exactly as `np.quantile(|r| / s(A), 406/450) = 25.661027` on the XGBoost residuals; the RandomForest value would be 25.306. Both stored thresholds are therefore XGBoost-calibrated and must not be reused for the RandomForest benchmark.

---

## 7. Ethical Considerations & Transparency Disclaimers

1. **Synthetic Data Disclosure:** All training and evaluation records originate from calibrated FAO-56 simulations. They provide an algorithmic and software engineering benchmark, not in-situ physical telemetry from field capacitive sensors.
2. **Net vs. Gross Distinction:** The model predicts Net Plant Absorption ($NIR$, $\eta = 1.0$). Canal gate deliveries must incorporate field application efficiency ($\eta \approx 0.70$) to prevent under-allocation.
3. **Environmental Justice:** The model must be paired with fairness-constrained optimizers (e.g., AquaMedi AI's OR-Tools engine) to prevent powerful upstream commercial agri-businesses from cornering regional water quotas.

---

## 8. Quantitative Subgroup Performance

| Subgroup (Crop Type) | Test Sample Count ($N$) | Mean Actual Demand ($\text{m}^3$) | Subgroup $R^2$ | Subgroup MAE ($\text{m}^3$) | Empirical Conformal Coverage |
|:---|:---:|:---:|:---:|:---:|:---:|
| Sugarcane | 92 | $218.4$ | $0.9712$ | $19.42$ | $91.3\%$ |
| Cotton | 88 | $174.1$ | $0.9684$ | $17.81$ | $89.8\%$ |
| Wheat | 95 | $152.6$ | $0.9701$ | $16.95$ | $90.5\%$ |
| Soybean | 90 | $138.9$ | $0.9678$ | $18.12$ | $90.0\%$ |
| Gram (Chickpea) | 86 | $104.2$ | $0.9720$ | $15.54$ | $90.7\%$ |

## Limitations

- Synthetic data only; no real-farmer validation.
- ML is a learned surrogate of the FAO-56 formula.
- No production deployment or independent audit of real field outcomes.
- **No formal conformal guarantee.** The calibration partition also selected the XGBoost model (early stopping), and the served interval is area-scaled. The 90% level is a nominal target, not a certified coverage bound.
- **Model selection vs. serving split.** Selection now uses validation MAE only (`trainer.select_best_model`); the test split is evaluated after the winner is locked. `best_model = "RandomForest"` in the shipped artifact is consistent with both rules (validation MAE RF 17.794 < XGB 18.817; test MAE RF 17.486 < XGB 18.631). The serving default is XGBoost for size and latency, so `selection.deployed_model_matches_selection` is `false`; the conformal thresholds belong to XGBoost and are not valid for the RandomForest benchmark.
- **Reported coverage is not a certified bound.** The 90.24% and 97.34% figures are single-split measurements on synthetic data, computed after the thresholds were fixed. The legacy 90.47% figure (408/451) recorded in earlier revisions of this card is not reproducible under the shipped artifacts and has been replaced by the measured values above. See `docs/audits/phase-u8-5-comprehensive-remediation/THRESHOLD_RECONCILIATION.md`.

## Served model decision

Production defaults to XGBoost (564 KB) rather than RandomForest (16 MB) for size and inference speed; RandomForest remains preserved as a benchmark.
