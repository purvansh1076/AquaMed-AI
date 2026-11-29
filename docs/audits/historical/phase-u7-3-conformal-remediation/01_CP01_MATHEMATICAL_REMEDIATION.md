# Phase U7.3 — Audit Document 01: Mathematical Remediation of Defect CP-01

**Document ID:** `AQUA-AUDIT-U7.3-CP01`  
**Date:** 2026-11-15  
**Author:** Antigravity Autonomous Systems Engineering & Audit  
**Target Repository:** [purvansh1076/AquaMed-AI](https://github.com/purvansh1076/AquaMed-AI)  
**Remediation Branch:** `fix/conformal-small-sample-remediation`  
**Base Commit (`main` HEAD):** [`f4d573d42929aca616c9f3f72b084f5e3514673d`](https://github.com/purvansh1076/AquaMed-AI/commit/f4d573d42929aca616c9f3f72b084f5e3514673d)  
**Status:** REMEDIATED & VERIFIED  

---

## 1. Executive Summary

During Phase U7.2, an independent mathematical audit identified defect **CP-01**: when the calibration sample size $n$ satisfies $n < \frac{1-\alpha}{\alpha}$, the 1-based conformal order-statistic index $k = \lceil(n+1)(1-\alpha)\rceil$ strictly exceeds the sample size $n$ ($k > n$). The production helper method `_finite_sample_quantile_level` clamped the quantile level to $1.0$, which selected the sample maximum $s_{(n)}$. Under the standard exchangeability assumption of conformal prediction, the coverage probability of the sample maximum is at most $\frac{n}{n+1} < 1-\alpha$. Consequently, the engine produced finite intervals while asserting distribution-free $(1-\alpha)$ coverage, delivering empirical coverage as low as $50.0\%$ for $n=1$ and $83.33\%$ for $n=5$ against a nominal $90\%$ confidence specification.

This document details the mathematical analysis, discrete order-statistic implementation, boundary behavior, and unit-test verification that remediated defect CP-01.

---

## 2. Mathematical Foundations of Split Conformal Prediction

### 2.1 The Exchangeability Principle and Order Statistics

Let $(X_1, Y_1), \dots, (X_n, Y_n)$ be exchangeable calibration data points drawn from an unknown joint distribution $P_{XY}$, and let $(X_{n+1}, Y_{n+1})$ be a new test point drawn from the same distribution. Let $\hat{\mu}: \mathcal{X} \to \mathbb{R}$ be a trained regression model (such as AquaMedi AI's XGBoost water demand estimator) and let $s(x) > 0$ be a difficulty/scaling function (e.g., parcel area scaling).

For each sample $i \in \{1, \dots, n, n+1\}$, define the normalized nonconformity score:
$$
S_i = \frac{|Y_i - \hat{\mu}(X_i)|}{s(X_i)}
$$
Because the sample pairs $(X_1, Y_1), \dots, (X_{n+1}, Y_{n+1})$ are exchangeable and the score function $S(\cdot)$ is symmetric with respect to permutations, the scores $S_1, \dots, S_n, S_{n+1}$ are exchangeable real-valued random variables.

Assuming continuous score distributions (ties occur with probability zero, addressed in Section 4.3), the rank of the test score $S_{n+1}$ among the $n+1$ scores is uniformly distributed on the discrete set $\{1, 2, \dots, n+1\}$:
$$
\mathbb{P}(S_{n+1} \text{ has rank } r) = \frac{1}{n+1}, \quad \forall r \in \{1, \dots, n+1\}
$$
Let $S_{(1)} \le S_{(2)} \le \dots \le S_{(n)}$ denote the ordered calibration scores. A prediction set with nominal coverage $1 - \alpha$ is constructed by finding a threshold $\hat{q}$ such that:
$$
\mathbb{P}(S_{n+1} \le \hat{q}) \ge 1 - \alpha
$$
For any integer index $k \in \{1, \dots, n\}$, setting $\hat{q} = S_{(k)}$ yields:
$$
\mathbb{P}(S_{n+1} \le S_{(k)}) = \frac{k}{n+1}
$$
To guarantee $\mathbb{P}(S_{n+1} \le \hat{q}) \ge 1 - \alpha$, we require:
$$
\frac{k}{n+1} \ge 1 - \alpha \iff k \ge (n+1)(1-\alpha)
$$
Because $k$ must be an integer, the smallest valid index is:
$$
k^* = \lceil(n+1)(1-\alpha)\rceil
$$

---

## 3. Defect Analysis: Why Clamping Level to 1.0 Broke the Guarantee

### 3.1 The Small-Sample Boundary Condition

The requirement that $k^* \le n$ imposes an exact mathematical lower bound on the calibration sample size $n$:
$$
\lceil(n+1)(1-\alpha)\rceil \le n
$$
Since $n$ is an integer:
$$
(n+1)(1-\alpha) \le n \iff (n+1) - (n+1)\alpha \le n \iff 1 \le (n+1)\alpha \iff n \ge \frac{1-\alpha}{\alpha}
$$
For AquaMedi AI's default nominal confidence level $1 - \alpha = 0.90$ ($\alpha = 0.10$):
$$
n \ge \frac{1 - 0.10}{0.10} = \frac{0.90}{0.10} = 9
$$
Whenever $n < 9$ (i.e., $n \in \{0, 1, 2, 3, 4, 5, 6, 7, 8\}$):
$$
k^* = \lceil(n+1)(0.90)\rceil > n
$$

### 3.2 The Flawed Pre-Remediation Implementation

In the original `backend/app/ml/group_conformal.py`, lines 21–29 implemented:
```python
@staticmethod
def _finite_sample_quantile_level(n: int, alpha: float) -> float:
    # Standard split conformal finite-sample correction:
    # k = ceil((n + 1) * (1 - alpha)); level = k / n, capped at 1.0.
    if n <= 0:
        return 1.0
    import math
    level = math.ceil((n + 1) * (1.0 - alpha)) / n
    return min(1.0, max(0.0, level))
```
When $n < 9$ and $\alpha = 0.10$:
- For $n=5$: $k = \lceil 6 \times 0.90 \rceil = 6$. `level = 6 / 5 = 1.20`.
- Clamped: `min(1.0, 1.20) = 1.0`.
- In `calibrate()`, `np.quantile(scores, 1.0)` selected $S_{(5)} = \max(S_1, \dots, S_5)$.
- The theoretical coverage probability under exchangeability is:
  $$
  \mathbb{P}(S_6 \le S_{(5)}) = \frac{5}{5 + 1} = \frac{5}{6} \approx 83.33\% < 90.0\%
  $$
- For $n=1$: $k = \lceil 2 \times 0.90 \rceil = 2$. Clamped `level = 1.0`. Theoretical coverage is $\frac{1}{2} = 50.0\% < 90.0\%$.

Clamping the level to $1.0$ effectively pretended that the sample maximum achieved the $90\%$ quantile, which is mathematically false under distribution-free exchangeability.

---

## 4. The Remediated Implementation

### 4.1 Order-Statistic and Quantile Methods

The remediation replaces heuristic level clamping with exact discrete order-statistic selection and explicit insufficiency signaling:

```python
@staticmethod
def _finite_sample_order_statistic_index(n: int, alpha: float) -> Optional[int]:
    """
    Computes 1-based conformal order-statistic index:
        k = ceil((n + 1) * (1 - alpha))
    
    Returns None if n <= 0, alpha not in (0, 1), or if k > n (which occurs
    when n < (1 - alpha) / alpha). In the latter case, even the maximum score
    s_{(n)} achieves coverage at most n / (n + 1) < 1 - alpha, meaning no
    finite threshold can satisfy the distribution-free guarantee.
    """
    if n <= 0 or alpha <= 0.0 or alpha >= 1.0:
        return None
    k = math.ceil((n + 1) * (1.0 - alpha))
    if k > n:
        return None
    return k

@staticmethod
def _finite_sample_quantile_level(n: int, alpha: float) -> Optional[float]:
    """
    Computes the finite-sample quantile level k / n.
    Returns None if calibration sample size is insufficient (k > n or n <= 0).
    """
    k = GroupConformalPredictor._finite_sample_order_statistic_index(n, alpha)
    if k is None:
        return None
    return k / n
```

### 4.2 Exact Discrete Quantile Evaluation

Rather than relying on continuous interpolation methods (`np.quantile(..., method="linear")`) which can introduce boundary artifacts or float inaccuracies, the exact discrete order statistic is selected:

```python
@classmethod
def _compute_conformal_quantile(
    cls, scores: np.ndarray, alpha: float
) -> Tuple[float, int, Optional[int]]:
    """
    Computes conformal quantile threshold using the exact discrete order statistic.
    
    Returns:
        (quantile_threshold, sample_size_n, order_statistic_k)
        If sample size is insufficient, returns (float('inf'), n, None).
    """
    clean = np.asarray(scores, dtype=float)
    clean = clean[np.isfinite(clean)]
    n = len(clean)
    k = cls._finite_sample_order_statistic_index(n, alpha)
    if k is None or n == 0:
        return float("inf"), n, None

    # Exact discrete order statistic: 1-based k -> 0-based index k - 1
    sorted_scores = np.sort(clean)
    q = float(sorted_scores[k - 1])
    return q, n, k
```

### 4.3 Ties in Calibration Scores

In agricultural datasets, discrete sensor readings or repeated zero-residual predictions can produce identical scores ($S_{(i)} = S_{(i+1)}$). By sorting the array and selecting index $k - 1$, the threshold $q = S_{(k)}$ satisfies:
$$
\sum_{i=1}^n \mathbb{I}(S_i \le q) \ge k
$$
By the properties of conformal order statistics (Vovk et al., 2005, Proposition 2.4), even in the presence of ties:
$$
\mathbb{P}(S_{n+1} \le S_{(k)}) \ge \frac{k}{n+1} \ge 1 - \alpha
$$
This ensures the finite-sample validity guarantee is strictly conservative.

---

## 5. Sample Size Boundary Table ($\alpha = 0.10$, Nominal $90\%$)

| Sample Size $n$ | $k = \lceil(n+1)(0.90)\rceil$ | $k \le n$? | Pre-Remediation Level | Remediated Level / Index | Theoretical Coverage | Status |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 0 | 1 | No | 1.0 | `None` / `inf` | 0.00% | `INSUFFICIENT_CALIBRATION_DATA` |
| 1 | 2 | No | 1.0 (clamped) | `None` / `inf` | 50.00% | `INSUFFICIENT_CALIBRATION_DATA` |
| 2 | 3 | No | 1.0 (clamped) | `None` / `inf` | 66.67% | `INSUFFICIENT_CALIBRATION_DATA` |
| 3 | 4 | No | 1.0 (clamped) | `None` / `inf` | 75.00% | `INSUFFICIENT_CALIBRATION_DATA` |
| 4 | 5 | No | 1.0 (clamped) | `None` / `inf` | 80.00% | `INSUFFICIENT_CALIBRATION_DATA` |
| 5 | 6 | No | 1.0 (clamped) | `None` / `inf` | 83.33% | `INSUFFICIENT_CALIBRATION_DATA` |
| 6 | 7 | No | 1.0 (clamped) | `None` / `inf` | 85.71% | `INSUFFICIENT_CALIBRATION_DATA` |
| 7 | 8 | No | 1.0 (clamped) | `None` / `inf` | 87.50% | `INSUFFICIENT_CALIBRATION_DATA` |
| 8 | 9 | No | 1.0 (clamped) | `None` / `inf` | 88.89% | `INSUFFICIENT_CALIBRATION_DATA` |
| **9** | **9** | **Yes** | **1.0** | **1.0 ($k=9$)** | **90.00%** | **`SUCCESS`** |
| 10 | 10 | Yes | 1.0 | 1.0 ($k=10$) | 90.91% | `SUCCESS` |
| 19 | 18 | Yes | 0.9474 | 0.9474 ($k=18$) | 90.00% | `SUCCESS` |
| 100 | 91 | Yes | 0.9100 | 0.9100 ($k=91$) | 90.10% | `SUCCESS` |
| 450 | 406 | Yes | 0.9022 | 0.9022 ($k=406$) | 90.02% | `SUCCESS` |

---

## 6. Verification Summary

Unit tests in `backend/tests/test_group_conformal_remediation.py`:
- `test_finite_sample_level_small`: Verified $n=10 \implies level = 1.0$.
- `test_finite_sample_level_large`: Verified $n=100 \implies level = 0.91$.
- `test_finite_sample_level_insufficient_sample_size`: Verified $n \in \{0, 1, 2, 3, 4, 5, 6, 7, 8\}$ returns `None`.
- `test_finite_sample_level_exact_boundary`: Verified $n=9 \implies k=9, level = 1.0$.
- `test_finite_sample_level_various_alphas`: Verified boundary transition for $\alpha=0.05$ at $n=19$ and $\alpha=0.20$ at $n=4$.
- `test_insufficient_calibration_data_predict_interval`: Verified that undersized calibration yields `status: "INSUFFICIENT_CALIBRATION_DATA"`, `lower_bound_m3: 0.0`, `upper_bound_m3: inf`.
- `test_exact_discrete_order_statistic_vs_interpolation`: Verified discrete $s_{(k)}$ extraction.
- `test_ties_and_non_finite_scores`: Verified tie robustness and NaN/Inf sanitization.

All tests passed with zero regressions. Defect CP-01 is fully remediated.
