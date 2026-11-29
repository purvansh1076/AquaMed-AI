# Model-to-Threshold Provenance (F4)

**Question:** were the served XGBoost model and the stored conformal thresholds produced from the same
model's residuals? And is `best_model = "RandomForest"` stale?

**Answer:** yes to the first — proven numerically. No to the second — `best_model` is correct under its
own rule; the mismatch is between *selection* and *serving*, not a stale field.

---

## 1. The traced path

| Stage | Implementation | Evidence |
|:--|:--|:--|
| Model training | `trainer.train_random_forest` / `trainer.train_xgboost` | RF `fit(X_train)`; XGB `fit(..., eval_set=[(X_val, y_val)])` |
| Model selection (iteration) | XGB early stopping, `early_stopping_rounds = 20` | `best_iteration` retained |
| Model selection (family) | `best_model_name = "XGBoost" if xgb_mae <= rf_mae else "RandomForest"` | `evaluation_results.json.best_model` |
| Residual generation | `|y_val − ŷ_val|` on the val split | reproduced, n = 450 |
| Quantile calculation | `np.quantile(..., 406/450, method="linear")` | reproduced for both scores |
| Artifact serialization | `conformal.q_hat_m3`, `conformal.q_norm_m3`, `conformal.confidence_level` | hand-appended in commit `8e7cf9c`; no writer script exists |
| Runtime model loading | `WaterDemandPredictor.from_artifacts(model_dir, model_name="XGBoost")` | default argument, not `best_model` |
| Interval construction | `conformal_predictor.predict_interval` → `threshold · s(A)` | served path, `use_normalized=False` |

## 2. Proof that the thresholds are XGBoost-calibrated

The two stored values cannot both come from RandomForest, and reproduce together from XGBoost:

| Quantity | XGBoost | RandomForest | Artifact |
|:--|--:|--:|--:|
| `q_hat` exact (abs residual) | 44.583988 | 44.484181 | — |
| `q_hat` interpolated | **44.676646** | 44.504416 | **45.68** (see F3) |
| `q_norm` exact | 25.621350 | 25.201495 | — |
| `q_norm` interpolated | **25.661027** | 25.306126 | **25.661** ✅ |

`25.661` matches the XGBoost interpolated value to `2.7 × 10⁻⁵` and differs from the RandomForest value
by `0.355` — far outside any rounding. Both stored thresholds are therefore derived from **XGBoost**
validation residuals. Pairing status: **verified for XGBoost; not valid for RandomForest.**

## 3. `best_model = "RandomForest"` — not stale, but not what is served

Recomputed from the artifact's own metrics:

| Model | Test MAE (m³) | Test RMSE | Test R² |
|:--|--:|--:|--:|
| RandomForest | **17.486476** | 27.376145 | 0.973706 |
| XGBoost | 18.631269 | 29.266090 | 0.969950 |

The trainer's rule is "lowest test MAE wins", so `best_model = "RandomForest"` is **the correct output of
that rule**. It is not stale metadata. What is true is:

- The **served** model is XGBoost, because `WaterDemandPredictor.from_artifacts` defaults to
  `model_name="XGBoost"`, and `docs/AQUAMEDI_AI_MODEL_CARD.md` documents the reason (XGBoost artifact is
  564 KB vs RandomForest 16 MB; inference speed). That is a deliberate serving decision, not a bug.
- `best_model` was never used to choose the served model, so the artifact's "best" and the deployment's
  "served" describe different things.

**Correction to the U8.3 framing:** U8.3 described `best_model` as possibly stale. This phase's
recomputation shows the field is consistent with its definition; the finding should be stated as
*selection/serving divergence*, not stale metadata. No artifact field was changed.

## 4. Why the threshold must not be reused for RandomForest

Measured on the 451 test records:

| Construction | XGBoost | RandomForest |
|:--|--:|--:|
| `ŷ ± 45.68` (unscaled) | 90.24% | **89.80%** |
| `ŷ ± 45.68 · s(A)` | 97.34% | **98.00%** |
| `ŷ ± 25.661 · s(A)` (normalised) | 90.24% | 90.24% |

At the recorded threshold the RandomForest benchmark falls below the 90% target (89.80%). The threshold
is an XGBoost statistic; applying it to a different model is not justified by anything in the artifact.
This is recorded in the model card and pinned by
`test_recorded_threshold_is_pinned_and_conservative`.

## 5. Pairing summary

| Property | Status |
|:--|:--|
| Threshold ← XGBoost residuals | **verified** (`q_norm` exact match) |
| Served model ← XGBoost artifact | **verified** (`from_artifacts` default) |
| Served model ← `best_model` | **false by design**, documented |
| Threshold reusable for RandomForest | **false** (89.80% coverage) |
| Same *run* as the served `.joblib` | **inferred, not proven** — the artifact records no training-run id, timestamp, or hash of the model it was computed from. Residual reproduction from the shipped model matches, which is strong evidence, but the persisted linkage is absent |
| Calibration split untouched by model selection | **false** (F1) |

The last two rows are the honest limits of what the repository can prove. The numeric reproduction is
consistent with the shipped model; the *documentary* link between a specific `.joblib` and a specific
threshold value is not recorded anywhere and would need to be added by the training pipeline.
