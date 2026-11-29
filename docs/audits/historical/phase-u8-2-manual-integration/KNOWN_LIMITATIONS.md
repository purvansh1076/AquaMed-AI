# AquaMedi AI — Known Statistical & System Limitations Disclosure

**Document ID:** `KNOWN_LIMITATIONS.md`  
**Phase:** U8.2 — Manual Integration & Regression Validation  
**Date:** November 29, 2026  
**Auditor:** Statistical Verification & Machine Learning Operations Lead  
**Scope:** Conformal Prediction Guarantees, Machine Learning Inferences, and Allocation Optimization  

---

## 1. Purpose of This Disclosure

AquaMedi AI emphasizes scientific honesty and statistical truthfulness over ungrounded claims. This document provides an exhaustive, mathematically rigorous inventory of known limitations, domain boundaries, and assumptions inherent in the integrated system.

---

## 2. Statistical Conformal Prediction Limitations

### 2.1 Marginal Coverage vs. Individual Probability
* **Mathematical Reality:** Split conformal prediction guarantees marginal coverage:
  $$\mathbb{P}_{(X, Y) \sim \mathcal{D}}(Y_{n+1} \in C(X_{n+1})) \ge 1 - \alpha$$
* **Limitation:** This guarantee holds **on average** across repeated draws from the data distribution $\mathcal{D}$. It does **not** imply that for any specific farmer, parcel, or individual prediction $X = x$, the conditional probability $\mathbb{P}(Y \in C(x) \mid X = x)$ is exactly $90\%$.
* **Frontend Enforcement:** The user interface explicitly avoids phrases such as *"There is a 90% chance this specific crop will consume between A and B"* and instead states: *"Under marginal exchangeability, 90% of future observations from this distribution are expected to fall within these bounds."*

### 2.2 Group-Conditional Guarantees and Exchangeability
* **Condition for Group Guarantee:** The system reports `group_conditional_guarantee = true` only when the crop-specific calibration sample size $n_g \ge 30$.
* **Limitation:** Within-group validity strictly requires that observations within that crop category are exchangeable. If unobserved latent factors (e.g., localized soil salinity, micro-climates, farmer irrigation skill) systematically partition the crop group, conditional coverage for an unfavorable subgroup may be lower than nominal.
* **Fallback Behavior:** For groups with $n_g < 30$ or unknown crop types, the predictor falls back to marginal calibration (`coverage_type = "marginal_fallback"`), setting `group_conditional_guarantee = false`.

### 2.3 Empirical Calibration Set Split Independence
* **Training Partitioning:** In the current offline training pipeline, the validation partition ($N=450$) was utilized both for early stopping of the XGBoost regressor and as the calibration nonconformity set to compute $\hat{q} = 45.68\text{ m}^3$.
* **Limitation:** In textbook split conformal prediction, the calibration set must be strictly independent of the training and model selection process. Using validation residuals from a model tuned on the same validation set can theoretically introduce minor optimism bias.
* **Empirical Finding:** On the held-out test set ($N=450$), the empirical coverage was measured at **$91.33\%$** (exceeding the nominal $90.00\%$ target). Nonetheless, future retraining pipelines should implement a strict three-way split (Train / Early Stopping / Conformal Calibration) to satisfy pristine statistical isolation.

### 2.4 Heteroscedastic Area Scaling Heuristic
* **Function:** The parcel area scaling multiplier is defined as:
  $$s(A) = 0.8 + 0.2 \times \max(0.5, \min(5.0, A_{\text{ha}}))$$
* **Limitation:** While applying any positive scaling factor $s(X)$ preserves the validity of split conformal prediction (since residuals $s_i = |y_i - \hat{y}| / s(X_i)$ remain exchangeable under the null), this function is a heuristic approximation of variance heteroscedasticity. If parcel variance grows super-linearly with area, interval efficiency may be suboptimal for very large parcels ($> 10\text{ ha}$).

### 2.5 Distribution Shifts & Climate Extremes
* **Exchangeability Assumption:** Conformal prediction assumes that future observations $(X_{n+1}, Y_{n+1})$ are exchangeable with the calibration set.
* **Limitation:** In scenarios of unprecedented climate anomalies (e.g., once-in-a-century droughts, severe heat waves exceeding historical training data), the exchangeability assumption is violated, and empirical coverage may degrade below $1 - \alpha$.

---

## 3. Water Allocation & Optimization Limitations

### 3.1 Linear Programming vs. Physical Hydrology
* **Mathematical Model:** The allocation engine optimizes water distribution across parcels using linear programming:
  $$\max \sum_{i} w_i \cdot x_i \quad \text{s.t.} \quad \sum_i x_i \le Q_{\text{total}}, \quad 0 \le x_i \le d_i$$
* **Limitation:** The LP model treats water as a perfectly fungible, instantaneously deliverable resource without hydraulic routing delays, seepage loss across canals, or evaporation during transport. Physical canal network constraints must be layered over these allocations for canal headgate operation.

### 3.2 Non-Binding Cooperative Negotiation
* **Agent Behavior:** The multi-agent negotiation system models farmer preferences and cooperative bargaining using concession curves and Pareto-optimal trade-offs.
* **Limitation:** In real-world agricultural cooperatives, legal water rights, prior-appropriation doctrines, and socio-political dynamics may override algorithmic fairness recommendations.

---

## 4. Frontend & Serialization Boundaries

### 4.1 Null Representation of Unbounded Intervals
* When calibration sample size is insufficient ($n < 9$ for $\alpha = 0.10$), the theoretical interval is $[0, \infty)$.
* Because JSON standards (RFC 8259) do not support IEEE 754 `Infinity`, the backend returns `upper_bound_m3: null` and `interval_width_m3: null`.
* Consumers of the API must handle `null` explicitly and must not interpret `null` as zero water demand.

---

## 5. Summary Statement of System Maturity

The system's statistical and architectural remediations provide robust, transparent, and defensible guarantees within documented bounds. All limitations are fully disclosed and observable through API metadata fields and UI indicators.
