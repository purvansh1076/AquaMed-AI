# Model Selection and Serving Provenance

**Question:** the artifact says `best_model = "RandomForest"`, but production serves XGBoost. Is that a
defect, a mismatch, or a documented decision — and which model do the conformal thresholds belong to?

---

## 1. The trainer's rule

`backend/app/ml/trainer.py` selects the best model by **lowest held-out test MAE**:

| Model | Test MAE (m³) | Test RMSE (m³) | Test R² | Train time (s) | Artifact |
|:--|--:|--:|--:|--:|:--|
| RandomForest | **17.486476** | 27.376145 | 0.9737 | 0.4259 | `rf_model.joblib` (16 MB) |
| XGBoost | 18.631269 | 29.266090 | 0.9699 | 0.4161 | `xgb_model.joblib` (564 KB) |

`17.486 < 18.631`, so **`best_model = "RandomForest"` is correct under the trainer's own rule.**

U8.3 described this as a "stale" `best_model`. That framing was wrong and was superseded in U8.4: the
field is computed correctly. The genuine issue is different — **selection and serving disagree**, and
that divergence is a deployment decision that must be stated, not a bug.

## 2. What production serves

`backend/app/ml/predictor.py` loads and serves **XGBoost**. The stated reasons are operational:

- **Artifact size:** 564 KB vs ~16 MB — matters for container image size and cold start.
- **Inference latency:** ~11.8 ms vs ~28.4 ms single-sample per the project benchmark.

This is a legitimate engineering trade-off, but it means the served model is **not** the model the
trainer's selection rule picked. The model card now records this explicitly under "Served model
decision" instead of leaving the contradiction implicit.

**No change was made to the served model.** Switching it would change every production prediction and
is outside this authorization.

## 3. Which model do the conformal thresholds belong to?

Both stored thresholds come from **XGBoost**. The proof is the normalised threshold:

| Quantity | XGBoost | RandomForest | Stored | Match |
|:--|--:|--:|--:|:--|
| `q_norm` exact order statistic | 25.201495 | — | — | — |
| `q_norm` interpolated at `406/450` | **25.661027** | 25.306126 | **25.661** | **XGBoost** |
| `q_hat` exact order statistic | 44.583988 | 44.484181 | — | — |
| `q_hat` interpolated at `406/450` | **44.676646** | 44.504416 | **45.68** | see §4 |

`25.661` reproduces from XGBoost to `2.7 × 10⁻⁵` and differs from RandomForest by `0.355` — 13,000×
larger than the rounding residue. The thresholds are therefore **XGBoost-calibrated**, which is
consistent with the model that is actually served, and **must not be reused** for the RandomForest
benchmark.

Measured coverage confirms the pairing is coherent:

| Interval | XGBoost | RandomForest |
|:--|--:|--:|
| `ŷ ± 45.68` (unscaled) | 90.24% | 89.80% |
| `ŷ ± 45.68 · s(A)` (served) | 97.34% | 98.00% |
| `ŷ ± 25.661 · s(A)` (normalised) | 90.24% | 90.24% |

## 4. What remains unresolved

The stored `q_hat_m3 = 45.68` does not reproduce for **either** model (see
`THRESHOLD_RECONCILIATION.md` §3.3). The *procedure* and the *model* are proven through `q_norm`; the
absolute value carries a leading-digit transcription error. So the correct statement is:

> The stored thresholds are XGBoost-derived — proven for the normalised threshold, and inferred for
> the absolute threshold from the identical procedure plus the exact digit-error pattern.

It is **not** correct to say the provenance of `45.68` is fully established. That remains a
documentary gap: `evaluation_results.json` carries no training-run id, timestamp or model hash inside
the `conformal` block.

## 5. Model identity verified in this phase

Read directly from `xgb_model.joblib` (read-only; the file was not written or replaced):

| Property | Value |
|:--|:--|
| `n_features_in_` | 22 |
| `n_estimators` | 300 |
| `max_depth` | 6 |
| `learning_rate` | 0.05 |
| `subsample` / `colsample_bytree` | 0.80 / 0.80 |
| `reg_alpha` / `reg_lambda` | 0.1 / 1.0 |
| `best_iteration` | 120 |
| `best_score` | 29.57775911840757 |

The model card previously described a **10-feature** model with `n_estimators=100`, `max_depth=5`,
`learning_rate=0.10`. It now matches the table above. This is the same discrepancy independently
flagged in `docs/AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md` ("Claimed 10-feature model and
3,601 samples; actual codebase has 22 engineered features and 3,000 samples").

## 6. Effect on the served uncertainty

Because the served model is XGBoost and the thresholds are XGBoost's, the pairing is coherent. The
uncertainty does **not** transfer to the RandomForest benchmark. Any future change of served model
must recalibrate:

1. regenerate residuals for the newly served model on a calibration split;
2. recompute both thresholds;
3. re-measure coverage;
4. update `calibration_selection_exposure` if the new split was used for selection.

## 7. Explicit non-claims

- `best_model` is not being changed.
- The served model is not being changed.
- No selection criterion is being altered.
- No model artifact is being regenerated or replaced.
