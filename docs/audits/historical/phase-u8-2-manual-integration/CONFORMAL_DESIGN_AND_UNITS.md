# AquaMedi AI — Conformal Prediction Architecture, Dimensional Units & Design Specification

**Document ID:** `CONFORMAL_DESIGN_AND_UNITS.md`  
**Phase:** U8.2 — Manual Integration & Regression Validation  
**Module:** `backend/app/ml/conformal_predictor.py` & `backend/app/ml/group_conformal.py`  
**Author:** Statistical Validation Specialist & FastAPI Architect  
**Date:** November 29, 2026  

---

## 1. Mathematical Foundation: Split Conformal Prediction

AquaMedi AI provides distribution-free, finite-sample prediction intervals for crop water demand ($Y \in \mathbb{R}^+$) based on the inductive split conformal prediction framework (Vovk et al., 2005; Lei et al., 2018; Angelopoulos & Bates, 2021).

### 1.1 Finite-Sample Order Statistic Derivation

Given a calibration dataset of exchangeable residuals $S = \{s_1, \dots, s_n\}$ and a user-specified miscoverage rate $\alpha \in (0, 1)$ (nominal confidence level $1 - \alpha = 0.90$):

1. The exact 1-based order-statistic index $k$ required to guarantee marginal coverage $\mathbb{P}(Y_{n+1} \in C(X_{n+1})) \ge 1 - \alpha$ is:
   $$k = \left\lceil (n + 1)(1 - \alpha) \right\rceil$$

2. **The Finite-Sample Boundary Condition ($k > n$):**
   The theoretical order statistic exists if and only if $k \le n$:
   $$(n + 1)(1 - \alpha) \le n \iff n + 1 - n\alpha - \alpha \le n \iff 1 - \alpha \le n\alpha \iff n \ge \frac{1 - \alpha}{\alpha}$$

3. **Defect CP-01 Resolution:**
   * When $n < \frac{1 - \alpha}{\alpha}$, even the maximum observed nonconformity score $s_{(n)}$ achieves coverage at most $\frac{n}{n + 1} < 1 - \alpha$.
   * Clamping $k$ to $n$ (or evaluating `min(1.0, k/n)`) falsely claims nominal coverage when no finite threshold exists.
   * **Remediated Behavior:** When $n < \frac{1 - \alpha}{\alpha}$, the engine strictly returns $q = \infty$, declares `status = "INSUFFICIENT_CALIBRATION_DATA"`, sets `upper_bound_m3 = float('inf')` (serializing to JSON `null`), and explicitly reports that calibration data is inadequate.

### 1.2 Boundary Value Matrix for $\alpha = 0.10$ ($90\%$ Nominal Confidence)

$$\frac{1 - \alpha}{\alpha} = \frac{0.90}{0.10} = 9.0$$

| Sample Size ($n$) | Theoretical $(n+1)(1-\alpha)$ | Order Statistic Index ($k$) | Valid $k \le n$? | Quantile Level ($k/n$) | Engine Status Output |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **0** | $0.90$ | $1$ | No ($1 > 0$) | `None` | `INSUFFICIENT_CALIBRATION_DATA` |
| **1** | $1.80$ | $2$ | No ($2 > 1$) | `None` | `INSUFFICIENT_CALIBRATION_DATA` |
| **5** | $5.40$ | $6$ | No ($6 > 5$) | `None` | `INSUFFICIENT_CALIBRATION_DATA` |
| **8** | $8.10$ | $9$ | No ($9 > 8$) | `None` | `INSUFFICIENT_CALIBRATION_DATA` |
| **9** | $9.00$ | $9$ | **Yes** ($9 = 9$) | $1.0000$ | `SUCCESS` |
| **10** | $9.90$ | $10$ | **Yes** ($10 = 10$) | $1.0000$ | `SUCCESS` |
| **30** | $27.90$ | $28$ | **Yes** ($28 \le 30$) | $0.9333$ | `SUCCESS` |
| **450** | $405.90$ | $406$ | **Yes** ($406 \le 450$) | $0.9022$ | `SUCCESS` |

---

## 2. Calibration Provenance & Dimensional Consistency

### 2.1 Calibration Dataset & Sample Size Provenance
* The active calibration dataset is the held-out validation partition ($N = 450$) documented in `backend/data/models/evaluation_results.json`:
  * `val_metrics.n_samples = 450`
  * `dataset.n_val = 450`
* For $n = 450$ and $\alpha = 0.10$, $k = \lceil 451 \times 0.90 \rceil = \lceil 405.9 \rceil = 406 \le 450$.
* The calibration sample count $N=450$ is verified and grounded in actual training splits.

### 2.2 Dimensional Units & Score Definitions

AquaMedi AI maintains two distinct nonconformity score spaces that must never be conflated:

1. **Physical Unit Residuals (`m3_absolute_residual`):**
   $$s_i = |y_i - \hat{y}_i| \quad [\text{m}^3]$$
   * **Target:** Served ML inference pipeline (`conformal_predictor.py` with `use_normalized=False`).
   * **Served Threshold:** $\hat{q} = 45.68\text{ m}^3$ (loaded from `conformal.q_hat_m3` in `evaluation_results.json`).
   * **Parcel Scaling:** $s(A) = 0.8 + 0.2 \times \max(0.5, \min(5.0, A_{\text{ha}}))$.
   * **Dimension:** $\hat{q} \times s(A)$ remains in physical volumetric units ($\text{m}^3$).

2. **Normalized Residuals (`m3_area_normalized_residual`):**
   $$s_i = \frac{|y_i - \hat{y}_i|}{s(A_i)} \quad [\text{dimensionless / scaled}]$$
   * **Target:** Research and group-conditional calibration (`group_conformal.py` and `use_normalized=True`).
   * **Threshold:** $q_{\text{norm}} = 25.6610$ (loaded from `conformal.q_norm_m3` in `evaluation_results.json`).
   * **Interval Reconstruction:** Margin = $q_{\text{norm}} \times s(A)$.

**Audit Certification:** At no point in the code is area scaling applied twice or omitted. Unit consistency is maintained across all execution branches.

---

## 3. Reconciled `ConformalPredictor` Design Specification

### 3.1 Class Constructor

```python
class ConformalPredictor:
    def __init__(
        self,
        q_hat: Optional[float] = None,
        q_norm: Optional[float] = None,
        confidence_level: float = 0.90,
        use_normalized: bool = False,
        calibration_sample_size: Optional[int] = 450,
    ) -> None:
```

* **Preserved Branch B Features:**
  * Default `use_normalized = False`: Ensures physical consistency with XGBoost absolute residuals.
  * `_load_q_hat_from_artifacts()`: Fails closed to `DEFAULT_Q_HAT_M3 = 45.68` if file is missing.
  * Singleton: `conformal_predictor = ConformalPredictor(q_hat=_load_q_hat_from_artifacts())`.
* **Integrated Branch A Features:**
  * `calibration_sample_size = 450`: Explicitly reported.
  * Finite-sample boundary check: Rejects $n < 9$ automatically.
  * Non-finite score check: Rejects NaN / Inf gracefully.

### 3.2 Method `predict_interval()` Response Schema

```typescript
interface ConformalIntervalResponse {
  predicted_demand_m3: number;
  point_prediction_m3: number; // Backward-compatibility alias
  lower_bound_m3: number;
  upper_bound_m3: number | null; // null when uncalibrated (RFC 8259)
  interval_width_m3: number | null;
  confidence_level: number; // 0.90
  is_critical_stage: boolean;
  crop_type?: string | null;
  coverage_type: "marginal" | "group_specific" | "unavailable";
  group_conditional_guarantee: boolean;
  calibration_source: "global" | "group" | null;
  calibration_sample_size: number | null;
  fallback_reason: string | null;
  status: "SUCCESS" | "INSUFFICIENT_CALIBRATION_DATA";
  method: string;
  interpretation: string;
}
```

---

## 4. Verification Summary

* Mathematical order statistics: **VERIFIED**
* Non-clamping of small samples: **VERIFIED**
* Unit scaling consistency: **VERIFIED**
* Provenance of $N=450$: **VERIFIED**
