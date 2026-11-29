# AquaMedi AI — Conformal Statistical Validation (U8.2)

**Document ID:** `CONFORMAL_STATISTICAL_VALIDATION.md`
**Scope:** mathematical correctness of the conformal implementation after U8.2
**Method:** static analysis + numerical recomputation on the seeded synthetic split
**Date:** November 28, 2026

---

## 1. Method

Split (inductive) conformal prediction with non-conformity score `s(x, y)`:

1. `k = ceil((n + 1) * (1 - alpha))` where `n` is the calibration size.
2. `q = s_(k)`, the k-th smallest calibration score.
3. `C(x) = { y : s(x, y) <= q }`.

Under exchangeability of calibration and test points, `P(Y ∈ C(X)) >= 1 - alpha`.
This requires `k <= n`; if `k > n` the largest score only reaches `n / (n + 1)`
coverage, which is below `1 - alpha`.

Recomputation used the seeded generator (`SyntheticDataGenerator(seed=42)`,
`n_samples=3000`) and `train_val_test_split(seed=42)`, reproducing split sizes
**2099 / 450 / 451** exactly as recorded in `evaluation_results.json`. The persisted
models (`xgb_model.joblib`, `rf_model.joblib`, `encoders.joblib`) were loaded and
**not** retrained or modified.

---

## 2. Measured Values

Calibration partition: `n = 450`, `alpha = 0.10`, `k = ceil(451 * 0.90) = 406`,
`k <= n`. Requirement `n >= (1-alpha)/alpha = 9` is satisfied.

| Quantity | XGBoost (served) | RandomForest |
| :--- | ---: | ---: |
| Exact order statistic `s_(406)` of `|y - ŷ|` | **44.584 m³** | 44.484 m³ |
| `np.quantile(p = 406/450)` (interpolated) | 44.677 m³ | 44.504 m³ |
| `np.quantile(0.90)` | 44.384 m³ | 44.076 m³ |
| Exact order statistic of `|y - ŷ| / s(A)` | 25.621 m³ | 25.201 m³ |
| Artifact-recorded `q_hat_m3` | **45.68 m³** | — |
| Artifact-recorded `q_norm_m3` | **25.661 m³** | — |

Held-out **test** split (`n = 451`) empirical coverage:

| Interval rule | Coverage |
| :--- | ---: |
| `ŷ ± s_(406)` (exact, unscaled) | **90.02%** |
| `ŷ ± 45.68` (artifact, unscaled) | 90.24% |
| `ŷ ± 45.68 · s(A)` (**served**) | **97.34%** |
| `ŷ ± 25.66 · s(A)` (normalized) | 90.24% |

RandomForest reference: exact 89.80%, `45.68·s(A)` 98.00%, normalized 89.80%.

---

## 3. Findings

### 3.1 The served threshold is conservative, not exact

The artifact records **45.68 m³**, but the exact 406th order statistic on the served
XGBoost model is **44.584 m³**. The difference (+1.10 m³, +2.46%) makes the deployed
interval wider than strictly required. Test coverage confirms this (90.24% vs 90.02%).

Two explanations are consistent with the evidence, and neither can be discriminated
from the repository alone:

* the constant was derived on a slightly different residual vector or model state, or
* it is a transcription error — one historical audit literally writes
  "44.68 m³ ≈ 45.68 m³", which suggests the leading digit was changed.

**Action taken:** none on the artifact. The value was **not** silently corrected,
because (a) artifacts must remain byte-identical, (b) the deployed behaviour is
conservative rather than unsafe, and (c) the true provenance is not provable from
the available evidence — which is exactly the condition under which the mandate
forbids inventing data. Instead:

* `load_calibration_provenance()` records the artifact value with `source = "artifact"`;
* `test_served_threshold_is_conservative_relative_to_exact_order_statistic` pins both
  the recorded value and the +5% upper bound on the discrepancy, so it cannot drift
  silently;
* this document records the discrepancy.

### 3.2 The served interval is not a strict split-conformal guarantee

`C(x) = ŷ ± q_hat · s(A)` with `s(A) = 0.8 + 0.2·clamp(A, 0.5, 5) ∈ [0.9, 1.8]`
multiplies a quantile of `|r|` by a point-dependent factor. Split conformal validity
requires `q` to be a quantile of the same score function evaluated on the test point.
The area multiplier is a heteroscedastic modelling adjustment, not part of the
conformal construction, so the strict guarantee does not transfer.

Empirically it is **over-covering** (97.34%), i.e. safe in direction, but that is an
empirical observation on one synthetic test split — not a guarantee.

**Action taken:** the served path is labelled
`guarantee_status = "heuristic_area_scaled_no_finite_sample_guarantee"` and its
interpretation string says the area scaling sits outside the strict guarantee. The
previous wording ("marginal statistical confidence") was removed, and the dependent
assertion in `test_group_conformal_remediation.py` was updated with an inline
justification.

### 3.3 The normalised construction is the statistically coherent one

Score `|r| / s(A)` with threshold `q_norm` and interval `q_norm · s(A)` is exactly
normalised split conformal (Lei et al., 2018). It achieves **90.24%** on the held-out
test split — nominal, not inflated. This is the construction the group predictor uses,
and it is the reason the two thresholds must never be swapped: `25.66 · s(A)` vs
`45.68 · s(A)` differ by 44% in width.

### 3.4 CP-01 boundary handling is correct

`finite_sample_order_statistic_index(n, alpha)` returns `None` for `n <= 0`,
`alpha ∉ (0,1)`, and `k > n`; `_compute_conformal_quantile` then returns
`(inf, n, None)`. No clamping of the level to 1.0 occurs anywhere.

Verified for `n ∈ {0,1,2,5,8,9,10,19,30,100,450}` × `alpha ∈ {0.05, 0.10, 0.20, 0.50}`:
the index is `None` exactly when `ceil((n+1)(1-alpha)) > n`, and equals the formula
otherwise (`test_order_statistic_index_none_iff_k_exceeds_n`).

### 3.5 Exact order statistic vs interpolation

`_compute_conformal_quantile` selects `sorted_scores[k-1]`. Proven by
`test_exact_order_statistic_is_not_interpolated`: for `n=10, alpha=0.20, k=9` it
returns **90.0**, while `np.quantile(scores, 0.9)` returns **91.0**. Ties are
preserved (`test_order_statistic_ignores_ties_and_non_finite_scores`), and
`NaN`/`±Inf` scores are filtered before counting `n`
(`test_order_statistic_all_non_finite_is_unavailable`).

### 3.6 Floating-point boundary defect (found and fixed)

`minimum_calibration_size` uses `(1-alpha)/alpha`, which in binary floating point is
`9.000000000000002` for `alpha = 0.10`. Uncorrected, `ceil` returns **10** and a
perfectly valid `n = 9` calibration set would be rejected as insufficient. Fixed with
a `1e-9` epsilon; regression-tested at 80/90/95/50% confidence
(`test_minimum_calibration_size`). The multiplication-based order-statistic formula
was unaffected (`10 * 0.9 == 9.0` exactly).

---

## 4. Guarantee-Label Semantics

| `guarantee_status` | Meaning | When emitted |
| :--- | :--- | :--- |
| `nominal_exchangeability_assumed` | Exact split-conformal construction | Normalised path with `n >= required` |
| `heuristic_area_scaled_no_finite_sample_guarantee` | Area-scaled absolute-residual interval; conservative in measurement, no formal guarantee | Served path with `n >= required` |
| `unverified` | Threshold usable, calibration size unknown | `sample_size is None` |
| `unavailable` | No interval may be reported | `n < required`, or threshold missing/non-finite/non-positive |

---

## 5. Explicit Non-Claims

* No claim that U7.5 audited this integrated implementation.
* No claim of formal conditional coverage for any group.
* No claim that `min_group_size = 30` establishes anything statistically.
* No claim of field or regional validity; all data is synthetic (FAO-56 derived).
* No claim of production readiness.
