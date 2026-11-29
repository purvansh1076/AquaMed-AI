# AquaMedi AI — Conformal Statistical Audit (U8.3)

**Document ID:** `CONFORMAL_STATISTICAL_AUDIT.md`
**Method:** independent recomputation from the seeded split and the committed models.
No retraining, no artifact writes, no fabricated data.

---

## 1. Procedure Under Audit

1. `k = ceil((n + 1)(1 − α))`, `q = s_(k)` (exact order statistic), `C(x) = ŷ ± q`.
2. Guarantee `P(Y ∈ C(X)) ≥ 1 − α` requires **exchangeability** of calibration and test
   points and `k ≤ n`.

Everything below checks the implementation against that definition, and then checks
whether the premises hold in this repository.

---

## 2. Implementation Correctness (verified in source)

| Requirement | Location | Verdict |
| :--- | :--- | :---: |
| Exact discrete order statistic | `group_conformal._compute_conformal_quantile` → `sorted_scores[k-1]` | ✅ |
| No interpolated quantiles | same | ✅ (proved by `test_exact_order_statistic_is_not_interpolated`: returns 90.0 where `np.quantile` gives 91.0) |
| `k > n` → unavailable, never clamped | `finite_sample_order_statistic_index` returns `None`; `_compute_conformal_quantile` returns `(inf, n, None)` | ✅ |
| Non-finite scores filtered | `clean = clean[np.isfinite(clean)]` | ✅ |
| `n = 0` handled | returns `(inf, 0, None)` | ✅ |
| Ties preserved | order statistic, no dedup | ✅ |
| Served threshold from artifact | `load_calibration_provenance()` | ✅ |
| Single source of truth for threshold | `ConformalPredictor.threshold` property | ✅ |
| Insufficient-state bounds | `0.0` / `inf` → JSON `null` | ✅ (see API audit) |

`minimum_calibration_size` and the order-statistic index both correctly return 9 for
α = 0.10; the earlier floating-point off-by-one (`0.9/0.1 = 9.000000000000002`) is fixed
with an epsilon and regression-tested.

---

## 3. Reproduced Numbers

Calibration partition reproduced exactly: **2099 / 450 / 451**, `n = 450`, `α = 0.10`,
`k = 406`, `k ≤ n`. Served model `xgb_model.joblib` reports `best_iteration = 120`.

| Quantity | XGBoost (served) | RandomForest |
| :--- | ---: | ---: |
| Exact `s_(406)` of `|r|` | **44.583988** | 44.484181 |
| `np.quantile(406/450)` | 44.676646 | 44.504416 |
| `np.quantile(0.90)` | 44.383902 | 44.075982 |
| Exact `s_(406)` of `|r|/s(A)` | 25.621350 | 25.201495 |
| `np.quantile(406/450)` of `|r|/s(A)` | **25.661027** | 25.306126 |

Held-out test coverage (`n = 451`):

| Interval rule | XGBoost | RandomForest |
| :--- | ---: | ---: |
| `ŷ ± 45.68` (artifact) | **90.24%** | 89.80% |
| `ŷ ± 44.676646` (interp) | 90.24% | 89.80% |
| `ŷ ± 44.583988` (exact) | 90.02% | 89.80% |
| `ŷ ± 45.68 · s(A)` (**served**) | **97.34%** | 98.00% |
| `ŷ ± 25.661 · s(A)` (normalized) | **90.24%** | 89.80% |

Both U8.2 figures (97.34% served, 90.24% normalized) reproduce **exactly**.

---

## 4. Does the Exchangeability Premise Hold?

### 4.1 Data-level exchangeability — plausible

All rows come from `SyntheticDataGenerator(seed=42)`, an i.i.d. FAO-56-based simulation,
split by `train_val_test_split(seed=42, stratify=scenario_type)`. There is no temporal or
site clustering that would obviously break exchangeability across splits.

### 4.2 Model-level exchangeability — **broken for the served model**

`trainer.train_xgboost` fits with `eval_set=[(X_val, y_val)]` and
`early_stopping_rounds = 20`; the persisted `best_iteration = 120` proves the mechanism ran.
The validation labels therefore **selected the model**. Calibration residuals produced by a
model selected on those same residuals are not exchangeable with a future point: the
selection step is a function of the calibration data.

Split-conformal validity requires the calibration set to be untouched by any step that used
the labels to choose the predictor. **It was touched.**

The random forest path has no early stopping (`best_iteration = None`), so for RandomForest
the validation split *is* a clean calibration set.

### 4.3 How large is the effect? — not detectable empirically

| Split | n | mean \|r\| | median | p90 | max |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Validation (calibration) | 450 | 18.817 | 11.079 | 44.384 | 167.11 |
| Test | 451 | 18.631 | 10.159 | 44.526 | 144.66 |

Validation residuals are **not smaller** than test residuals (mean is slightly *larger*),
and the 90th percentiles agree to 0.14 m³. Early stopping at round 120 of 300 evidently
prevented over-fitting rather than tuning to the validation noise. So the premise violation
is **structural, not measurable** on this split.

### 4.4 Consequence

* The production interval makes **no** finite-sample claim, so nothing false is asserted
  about the served path by its bounds.
* Any statement that the served XGBoost predictor delivers a *distribution-free finite-sample
  guarantee* is **not supportable**, because the calibration set was used for selection.
* The code's own label for the served path
  (`heuristic_area_scaled_no_finite_sample_guarantee`) is therefore correct — and the
  `method` field contradicting it is wrong (see API audit, finding F2).

---

## 5. Claim Classification

| Statement | Type | Status |
| :--- | :--- | :--- |
| `k = 406 ≤ 450`, order statistic exists | mathematical | ✅ verified |
| Exact order statistic is implemented | source fact | ✅ verified |
| Served interval = `q_hat · s(A)` | source fact | ✅ verified |
| `q_hat = 45.68` is the artifact value | source fact | ✅ verified |
| `q_hat = 45.68` is the calibrated quantile | **claim** | ❌ false — recompute gives 44.676646 |
| 90.24% / 97.34% test coverage | empirical measurement | ✅ reproduced |
| "Distribution-free finite-sample guarantee" for the served interval | **claim** | ❌ false (F2: area scaling + selection) |
| Calibration partition is a clean conformal set | **claim** | ❌ false for XGBoost (early stopping) |
| Group-conditional coverage | claim | ✅ not asserted anywhere |

---

## 6. Statistical Verdict

The conformal **implementation** is mathematically correct: exact order statistics, correct
finite-sample index, correct `k > n` refusal, no interpolation, no clamping. Every number
U8.2 reported is reproducible.

The **statistical claims attached to it** are partly wrong: the served model's calibration
set was used for early stopping, and one response field still promises a finite-sample
guarantee the implementation does not deliver. Those are the material findings.
