# Phase U7.3 — Audit Document 02: Group Fallback Remediation and Conditional Coverage Transparency (CP-02)

**Document ID:** `AQUA-AUDIT-U7.3-CP02`  
**Date:** 2026-11-15  
**Author:** Antigravity Autonomous Systems Engineering & Audit  
**Target Repository:** [purvansh1076/AquaMed-AI](https://github.com/purvansh1076/AquaMed-AI)  
**Remediation Branch:** `fix/conformal-small-sample-remediation`  
**Base Commit (`main` HEAD):** [`f4d573d42929aca616c9f3f72b084f5e3514673d`](https://github.com/purvansh1076/AquaMed-AI/commit/f4d573d42929aca616c9f3f72b084f5e3514673d)  
**Status:** REMEDIATED & VERIFIED  

---

## 1. Executive Summary

Defect **CP-02**, identified in Phase U7.2, pertained to silent global-threshold fallback in `GroupConformalPredictor`:
When a crop or soil subgroup had fewer calibration samples than `min_group_size = 30` (or was entirely unseen during calibration), the engine silently substituted the population-wide `global_q`. However, the API returned an identical assurance string:
> `"interpretation": "With 90% statistical confidence, actual field crop water requirement lies between ..."`

Phase U7.2 demonstrated through Monte Carlo simulation that when the majority group had low residual variance ($\sigma_A = 5.0\text{ m}^3$) and the minority group had elevated variance ($\sigma_B = 30.0\text{ m}^3, n_B = 20 < 30$), the pooled global quantile $\hat{q}_{\text{global}}$ was dominated by Group A. When evaluated on test samples from Group B, the fallback intervals achieved only **$27.08\%$ empirical coverage**, while the API asserted a 90% confidence guarantee.

This document details the architectural and semantic remediation of CP-02, introducing explicit transparency metadata, clear group-conditional guarantee flags, and distinct marginal fallback interpretations.

---

## 2. Marginal vs. Group-Conditional Conformal Coverage

### 2.1 The Theoretical Gap

Standard split conformal prediction guarantees **marginal** (population-average) coverage over the joint distribution of features, groups, and targets:
$$
\mathbb{P}_{(X, G, Y) \sim P}\left(Y \in \mathcal{C}(X)\right) \ge 1 - \alpha
$$
This guarantee averages over all groups $g \in \mathcal{G}$. It explicitly does **not** guarantee coverage conditionally within each group:
$$
\mathbb{P}_{(X, Y) \sim P}\left(Y \in \mathcal{C}(X) \mid G = g\right) \ge 1 - \alpha \quad \text{(NOT guaranteed by marginal conformal prediction)}
$$

To achieve **group-conditional** validity for group $g$, the calibration scores must be conditioned on $G = g$:
$$
k_g = \lceil(n_g + 1)(1 - \alpha)\rceil, \quad \hat{q}_g = S_{(k_g)}^{(g)}
$$
If $n_g \ge \frac{1-\alpha}{\alpha}$, then:
$$
\mathbb{P}\left(Y \in \mathcal{C}_g(X) \mid G = g\right) \ge 1 - \alpha
$$
However, if $n_g < \text{min\_group\_size}$ (or $n_g < 9$), calculating $\hat{q}_g$ is either statistically unreliable or mathematically impossible.

### 2.2 Why Silent Fallback is Unsafe in Agriculture

In water resource allocation and agronomy, farmers operate in heterogeneous micro-climates and soil strata:
- **Dominant Stratum:** Deep black cotton soil (loam) with drip irrigation; model residuals are small and predictable ($\sigma \approx 10\text{ m}^3$).
- **Minority Stratum:** Sandy/gravelly hillside plots with erratic flood irrigation; model residuals have high variance ($\sigma \approx 50\text{ m}^3$).

If sandy soil farmers comprise $5\%$ of the calibration data ($n_{\text{sand}} = 15 < 30$), their data is excluded from group-specific calibration and falls back to `global_q`. Because `global_q` is calibrated almost entirely on black cotton soil, the interval is far too narrow for the sandy soil farmer. Under-allocating water to high-risk farmers while certifying "90% confidence" can result in catastrophic crop failure.

---

## 3. The Remediated Transparency Schema

To eliminate deceptive assurances, the remediated `GroupConformalPredictor` implements a rich, transparent metadata dictionary on every prediction interval.

### 3.1 Metadata Fields Specification

| Field Name | Type | Permitted Values | Definition / Purpose |
|:---|:---|:---|:---|
| `group` | `Optional[str]` | Group identifier or `None` | The crop or stratum requested by the caller. |
| `coverage_type` | `str` | `"group_specific"`, `"marginal_fallback"`, `"unavailable"` | Nature of the coverage provided by the returned interval. |
| `group_conditional_guarantee` | `bool` | `True` or `False` | **Strictly `True` only when `coverage_type == "group_specific"`.** |
| `calibration_source` | `Optional[str]` | `"group"`, `"global"`, `None` | Which calibration dataset was used to derive the quantile threshold. |
| `calibration_sample_size` | `int` | $n_g$, $n_{\text{global}}$, or $0$ | Exact sample count utilized for calibration. |
| `fallback_reason` | `Optional[str]` | `None`, `"INSUFFICIENT_GROUP_SAMPLE_SIZE"`, `"UNKNOWN_GROUP"`, `"NO_GROUP_SPECIFIED"`, `"INSUFFICIENT_CALIBRATION_DATA"` | Explicit operational rationale for falling back or abstaining. |
| `status` | `str` | `"SUCCESS"`, `"INSUFFICIENT_CALIBRATION_DATA"` | Execution state of the prediction engine. |
| `method` | `str` | `"Group-Conditional Split Conformal Prediction"` or `"Split Conformal Prediction (Distribution-Free Finite-Sample Guarantee)"` | Conformal algorithm designation. |
| `interpretation` | `str` | Prose string | Unambiguous human-readable explanation reflecting exact guarantee status. |

---

## 4. Execution Logic and State Transitions

```mermaid
flowchart TD
    Start["Call predict_interval(point_prediction, farm_area, group)"] --> GroupCheck{"Is group provided?"}
    
    GroupCheck -->|Yes| GroupCalCheck{"Is group in self.group_q?"}
    GroupCheck -->|No| NoGroup["coverage_type = 'marginal_fallback'<br/>group_conditional_guarantee = False<br/>cal_source = 'global'<br/>fallback_reason = 'NO_GROUP_SPECIFIED'<br/>q = self.global_q"]
    
    GroupCalCheck -->|Yes| GroupCal["coverage_type = 'group_specific'<br/>group_conditional_guarantee = True<br/>cal_source = 'group'<br/>fallback_reason = None<br/>q = self.group_q[group]"]
    GroupCalCheck -->|No| SubReason{"Was group in calibration data?"}
    
    SubReason -->|"Yes (n_g < min_group_size)"| InsuffSize["fallback_reason = 'INSUFFICIENT_GROUP_SAMPLE_SIZE'<br/>coverage_type = 'marginal_fallback'<br/>group_conditional_guarantee = False<br/>cal_source = 'global'<br/>q = self.global_q"]
    SubReason -->|"No (unseen group)"| Unknown["fallback_reason = 'UNKNOWN_GROUP'<br/>coverage_type = 'marginal_fallback'<br/>group_conditional_guarantee = False<br/>cal_source = 'global'<br/>q = self.global_q"]
    
    GroupCal --> FinCheck{"Is q finite?"}
    NoGroup --> FinCheck
    InsuffSize --> FinCheck
    Unknown --> FinCheck
    
    FinCheck -->|Yes| Success["status = 'SUCCESS'<br/>Compute lower, upper, width<br/>Format calibrated interpretation"]
    FinCheck -->|No| Unavail["status = 'INSUFFICIENT_CALIBRATION_DATA'<br/>coverage_type = 'unavailable'<br/>group_conditional_guarantee = False<br/>lower = 0.0, upper = inf, width = inf"]
```

---

## 5. Precise Interpretation Text Patterns

The remediated interpretation string adapts dynamically to prevent over-claiming confidence:

### Case 1: Group-Specific Calibration ($n_g \ge 30, k_g \le n_g$)
```python
interpretation = (
    f"With nominal {int(self.confidence_level * 100)}% statistical confidence "
    f"(group-specific calibration for '{g_key}', N={cal_size}), "
    f"actual field crop water requirement lies between {lower} m³ and {upper} m³."
)
```
*Example:*  
`"With nominal 90% statistical confidence (group-specific calibration for 'sugarcane', N=120), actual field crop water requirement lies between 180.45 m³ and 264.31 m³."`

### Case 2: Marginal Fallback with Group Specified ($n_g < 30$ or Unseen Group)
```python
interpretation = (
    f"With nominal {int(self.confidence_level * 100)}% marginal confidence "
    f"(global calibration fallback, N={cal_size}; "
    f"group-conditional coverage not guaranteed for '{g_key}'), "
    f"actual field crop water requirement lies between {lower} m³ and {upper} m³."
)
```
*Example:*  
`"With nominal 90% marginal confidence (global calibration fallback, N=450; group-conditional coverage not guaranteed for 'exotic_berries'), actual field crop water requirement lies between 42.10 m³ and 93.42 m³."`

### Case 3: Marginal Calibration Without Group Specified (`group=None`)
```python
interpretation = (
    f"With nominal {int(self.confidence_level * 100)}% marginal confidence "
    f"(global calibration, N={cal_size}; "
    f"group-conditional coverage not guaranteed), "
    f"actual field crop water requirement lies between {lower} m³ and {upper} m³."
)
```

### Case 4: Insufficient Calibration Data ($k > n$)
```python
interpretation = (
    f"Calibration sample size is insufficient to guarantee "
    f"{int(self.confidence_level * 100)}% finite-sample coverage."
)
```

---

## 6. Verification and Test Proof

All four pathways are systematically verified in `backend/tests/test_group_conformal.py` and `backend/tests/test_group_conformal_remediation.py`:

1. **`test_group_conformal_fallback`:** Verified that when $n_{\text{wheat}} = 15 < 100$, interval returned contains:
   - `coverage_type == "marginal_fallback"`
   - `group_conditional_guarantee is False`
   - `calibration_source == "global"`
   - `fallback_reason == "INSUFFICIENT_GROUP_SAMPLE_SIZE"`
   - `status == "SUCCESS"`

2. **`test_group_conformal_large_group`:** Verified that when $n_a = 20 \ge 5$, interval returned contains:
   - `coverage_type == "group_specific"`
   - `group_conditional_guarantee is True`
   - `calibration_source == "group"`
   - `fallback_reason is None`
   - `status == "SUCCESS"`

3. **`test_group_conformal_unknown_group_fallback`:** Verified that when group is `"unknown"`, interval returned contains:
   - `coverage_type == "marginal_fallback"`
   - `group_conditional_guarantee is False`
   - `fallback_reason == "UNKNOWN_GROUP"`

4. **`test_group_conformal_no_group_specified`:** Verified that when `group=None`, interval returned contains:
   - `coverage_type == "marginal_fallback"`
   - `group_conditional_guarantee is False`
   - `fallback_reason == "NO_GROUP_SPECIFIED"`

Defect CP-02 is completely resolved with verified statistical transparency.
