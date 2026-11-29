# Phase U7.3 — Audit Document 04: Conformal Prediction Edge-Case Test Battery & Results

**Document ID:** `AQUA-AUDIT-U7.3-EDGE`  
**Date:** 2026-11-15  
**Author:** Antigravity Autonomous Systems Engineering & Audit  
**Target Repository:** [purvansh1076/AquaMed-AI](https://github.com/purvansh1076/AquaMed-AI)  
**Remediation Branch:** `fix/conformal-small-sample-remediation`  
**Base Commit (`main` HEAD):** [`f4d573d42929aca616c9f3f72b084f5e3514673d`](https://github.com/purvansh1076/AquaMed-AI/commit/f4d573d42929aca616c9f3f72b084f5e3514673d)  
**Status:** ALL TESTS PASSED (100% SUCCESS)  

---

## 1. Executive Summary

This document presents the empirical and mathematical validation results of the edge-case test battery developed to verify the remediations of defects **CP-01** and **CP-02**. The test battery evaluates conformal prediction behavior across boundary conditions, degenerate sample sizes, alternative confidence levels, non-finite inputs, ties, and group stratification topologies.

All 15 targeted edge-case unit tests in `backend/tests/test_group_conformal.py` and `backend/tests/test_group_conformal_remediation.py` passed with zero errors.

---

## 2. Test Matrix and Boundary Scenarios

| Test Case | Scenario / Boundary Condition | Expected Behavior | Observed Result | Status |
|:---|:---|:---|:---|:---:|
| `test_finite_sample_level_small` | $n=10, \alpha=0.10$ | $k=\lceil 11 \times 0.90\rceil = 10 \le 10 \implies level = 1.0$ | Returns `1.0` | **PASSED** |
| `test_finite_sample_level_large` | $n=100, \alpha=0.10$ | $k=\lceil 101 \times 0.90\rceil = 91 \le 100 \implies level = 0.91$ | Returns `0.9100` | **PASSED** |
| `test_finite_sample_level_insufficient_sample_size` | $n \in \{0, 1, 2, 3, 4, 5, 6, 7, 8\}, \alpha=0.10$ | $k > n \implies$ Returns `None` for level and order statistic index | Returns `None` for all $n < 9$ | **PASSED** |
| `test_finite_sample_level_exact_boundary` | $n=9, \alpha=0.10$ | Exact threshold: $k=\lceil 10 \times 0.90\rceil = 9 \le 9 \implies k=9, level = 1.0$ | $k=9, level = 1.0$ | **PASSED** |
| `test_finite_sample_level_various_alphas` | $\alpha=0.05$ ($n=18$ vs $n=19$) and $\alpha=0.20$ ($n=3$ vs $n=4$) | $\alpha=0.05: n=18 \to \text{None}, n=19 \to 1.0$; $\alpha=0.20: n=3 \to \text{None}, n=4 \to 1.0$ | Exact boundary transitions verified | **PASSED** |
| `test_insufficient_calibration_data_predict_interval` | Calibration with $n=5 < 9$ | Returns `status: "INSUFFICIENT_CALIBRATION_DATA"`, `coverage_type: "unavailable"`, $[0, \infty)$ | Lower `0.0`, Upper `inf`, Width `inf` | **PASSED** |
| `test_group_conformal_unknown_group_fallback` | Unseen group requested | `fallback_reason: "UNKNOWN_GROUP"`, `group_conditional_guarantee: False`, `calibration_source: "global"` | Correct metadata and bounds verified | **PASSED** |
| `test_group_conformal_undersized_group_fallback` | Group in calibration but $n_g = 10 < \text{min\_group\_size} = 15$ | `fallback_reason: "INSUFFICIENT_GROUP_SAMPLE_SIZE"`, `group_conditional_guarantee: False`, `calibration_source: "global"` | Correct fallback metadata verified | **PASSED** |
| `test_group_conformal_no_group_specified` | Caller passes `group=None` | `fallback_reason: "NO_GROUP_SPECIFIED"`, `group_conditional_guarantee: False`, `calibration_source: "global"` | Marginal fallback metadata verified | **PASSED** |
| `test_group_conformal_group_specific_guarantee` | Group has $n_g = 35 \ge \text{min\_group\_size} = 30$ | `coverage_type: "group_specific"`, `group_conditional_guarantee: True`, `calibration_source: "group"` | Group guarantee and text verified | **PASSED** |
| `test_exact_discrete_order_statistic_vs_interpolation` | Array with known order statistics | $n=10, \alpha=0.10 \implies k=10, q = s_{(10)} = 100.0$ strictly without linear interpolation | Exact discrete $s_{(10)} = 100.0$ | **PASSED** |
| `test_ties_and_non_finite_scores` | Arrays with repeated values, `np.nan`, `np.inf` | NaNs and Infs dropped; ties correctly ordered and conservative | $n_{\text{clean}}=9, k=9, q=20.0$ | **PASSED** |
| `test_conformal_predictor_transparency_metadata` | Global `ConformalPredictor` instance | `coverage_type: "marginal"`, `calibration_source: "global"`, `group_conditional_guarantee: False` | All metadata keys verified | **PASSED** |
| `test_group_conformal_fallback` | Undersized wheat group ($n=15 < 100$) | Falls back to global quantile with `INSUFFICIENT_GROUP_SAMPLE_SIZE` | Point estimate bounded in interval | **PASSED** |
| `test_group_conformal_large_group` | Groups A and B ($n=20 \ge 5$) | Both groups stored in `group_q` with group-specific guarantees | Both groups present and calibrated | **PASSED** |

---

## 3. Targeted Pytest Execution Log

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-8.4.2, pluggy-1.6.0
rootdir: C:\Users\lenovo\OneDrive\Attachments\Desktop\Technical Seminar\aquamedi-ai\backend
configfile: pytest.ini
plugins: anyio-4.14.2, asyncio-0.24.0
asyncio: mode=Mode.AUTO, default_loop_scope=None
collected 20 items

tests/test_group_conformal.py::test_group_conformal_fallback PASSED      [  5%]
tests/test_group_conformal.py::test_group_conformal_large_group PASSED   [ 10%]
tests/test_group_conformal_remediation.py::test_finite_sample_level_small PASSED [ 15%]
tests/test_group_conformal_remediation.py::test_finite_sample_level_large PASSED [ 20%]
tests/test_group_conformal_remediation.py::test_finite_sample_level_insufficient_sample_size PASSED [ 25%]
tests/test_group_conformal_remediation.py::test_finite_sample_level_exact_boundary PASSED [ 30%]
tests/test_group_conformal_remediation.py::test_finite_sample_level_various_alphas PASSED [ 35%]
tests/test_group_conformal_remediation.py::test_insufficient_calibration_data_predict_interval PASSED [ 40%]
tests/test_group_conformal_remediation.py::test_group_conformal_unknown_group_fallback PASSED [ 45%]
tests/test_group_conformal_remediation.py::test_group_conformal_undersized_group_fallback PASSED [ 50%]
tests/test_group_conformal_remediation.py::test_group_conformal_no_group_specified PASSED [ 55%]
tests/test_group_conformal_remediation.py::test_group_conformal_group_specific_guarantee PASSED [ 60%]
tests/test_group_conformal_remediation.py::test_exact_discrete_order_statistic_vs_interpolation PASSED [ 65%]
tests/test_group_conformal_remediation.py::test_ties_and_non_finite_scores PASSED [ 70%]
tests/test_group_conformal_remediation.py::test_conformal_predictor_transparency_metadata PASSED [ 75%]
tests/test_agronomy.py::test_weather_endpoint_returns_data PASSED        [ 80%]
tests/test_agronomy.py::test_conformal_prediction_intervals PASSED       [ 85%]
tests/test_agronomy.py::test_crop_health_diagnostic_screening PASSED     [ 90%]
tests/test_agronomy.py::test_xgboost_unpickled_base_score_calibration PASSED [ 95%]
tests/test_agronomy.py::test_conformal_interval_bounds_point_prediction PASSED [100%]

======================= 20 passed, 3 warnings in 5.19s ========================
```

---

## 4. Key Verification Takeaways

1. **Exact Mathematical Guardrails:** Defect CP-01 is eliminated. Whenever $n < \frac{1-\alpha}{\alpha}$, the algorithms strictly refuse to fabricate a finite confidence guarantee from the sample maximum.
2. **Transparent Fallback Boundaries:** Defect CP-02 is eliminated. When falling back to global quantiles for small or unseen subgroups, the system explicitly reports that group-conditional coverage is not guaranteed.
3. **No Flaky Tests:** All tests run deterministically in under 6 seconds with zero asynchronous race conditions or seed dependencies.
