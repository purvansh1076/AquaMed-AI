# Calibration Validity and Guarantee Status

**Question this document answers:** what may AquaMedi AI truthfully say about the coverage of its
prediction interval, and what does the code now enforce?

---

## 1. The training behaviour that decides the question

`backend/app/ml/trainer.py` fits XGBoost with early stopping driven by the validation split:

```python
model.fit(X_train, y_train, eval_set=[(X_val, y_val)], ...)
XGB_PARAMS["early_stopping_rounds"] = 20
```

The shipped booster confirms this at runtime (read-only inspection of `xgb_model.joblib`):

| Attribute | Value | Significance |
|:--|:--|:--|
| `best_iteration` | `120` | 120 of 300 trees were retained because they minimised validation error |
| `best_score` | `29.57775911840757` | equals `evaluation_results.json` → `XGBoost.val_metrics.rmse` = `29.57775935909683` |

`best_score` matching the recorded validation RMSE to 1e-6 proves the validation split drove early
stopping, and that the same 450 records were then used to compute the residual quantile.

**Consequence.** Gradient *parameters* were fitted on `train` only, but the *model* — specifically the
number of trees — was selected on `val`. The 450 residuals are therefore **selection-contaminated**:
they are not exchangeable with the errors the served model will make on future data. Split conformal
validity does not transfer.

## 2. What the interval actually computes

```
s(A)   = 0.8 + 0.2 * clip(A, 0.5, 5.0)          # heteroscedastic area scale
lower  = max(0.0, y_hat - q_hat * s(A))
upper  = y_hat + q_hat * s(A)
```

Two things sit outside the strict split-conformal construction:

1. `q_hat` is a residual quantile from a split that also selected the model (above).
2. The margin is multiplied by `s(A)` *after* calibration. In proper locally-weighted conformal
   prediction the normalised score `|y - ŷ| / s(A)` is what must be calibrated. The repository does
   contain that construction (`use_normalized=True`, `q_norm`), and it reproduces the artifact's
   `q_norm_m3` exactly — but the **served** path is the absolute-residual path.

So the 90% level is a **target**, not a bound.

## 3. The status lattice (as implemented)

`ConformalPredictor.guarantee_status()` evaluates in this precedence order:

| Order | Condition | `guarantee_status` | Meaning |
|:--:|:--|:--|:--|
| 1 | calibration sample size unknown | `unverified` | no claim of any kind |
| 2 | `n < 9` (alpha = 0.10) | `unavailable` | no finite threshold exists; interval withheld |
| 3 | threshold non-finite or ≤ 0 | `unavailable` | invalid calibration |
| 4 | absolute-residual path, `n ≥ 9` | `heuristic_area_scaled_no_finite_sample_guarantee` | **served path** |
| 5 | normalised path, arrays supplied, independence **declared** | `nominal_exchangeability_assumed` | caller owns the premise |
| 6 | normalised path, arrays supplied, independence **not** declared | `empirical_calibration_provenance_unverified` | empirical only |
| 7 | normalised path, artifact-backed | `empirical_calibration_model_selection_exposed` | empirical, selection-exposed |

`minimum_calibration_size(0.90) = 9`. The `-1e-9` in the computation absorbs the binary
floating-point result of `0.9 / 0.1 = 9.000000000000002`, which would otherwise round up to 10.

## 4. What changed in U8.5

Rules 3–5 of the mandate required that caller-supplied arrays not be treated as proof of independent
calibration. Before this phase, `provenance_source == "explicit"` mapped straight to
`nominal_exchangeability_assumed` on the normalised path — the same defect class as the
artifact-backed path that U8.4 fixed.

Now:

- `ConformalPredictor(..., calibration_sample_size=n)` alone yields
  `empirical_calibration_provenance_unverified` with `calibration_selection_exposure = "unknown"`.
- `ConformalPredictor(..., calibration_sample_size=n, declare_independent_calibration=True)` yields
  `nominal_exchangeability_assumed` with exposure `none_declared`.
- `GroupConformalPredictor.calibrate(..., declare_independent_calibration=False)` behaves identically.

The flag is an *attestation by the caller*, not a verification. It exists so that a caller who really
does hold an independent split can say so, while the default remains honest.

## 5. Forward-compatible guarantee metadata

| Field | Location | Values |
|:--|:--|:--|
| `guarantee_status` | response | the seven-value lattice above |
| `calibration_selection_exposure` | response (both predictors) | `val_split_used_for_model_selection` \| `none_declared` \| `unknown` |
| `provenance_source` | response | `artifact` \| `explicit` \| `fallback_default` \| `unknown` |
| `threshold_units` | response | `m3_absolute_residual` \| `m3_area_normalized_residual` |
| `group_conditional_guarantee` | response | always `false` on served paths |

## 6. The statistically sound partition that would allow a guarantee

Not implemented — it requires retraining, which is outside this authorization.

| # | Partition | Permitted use |
|:--:|:--|:--|
| 1 | training | gradient fitting only |
| 2 | model-selection / early-stopping | iteration and hyper-parameter choice only |
| 3 | untouched calibration | residual quantile only |
| 4 | independent final test | coverage measurement only |

With partitions 2 and 3 distinct, and with the normalised score calibrated rather than applied
afterwards, the nominal `1 - alpha` label would become defensible for partitions 3 and 4. Until the
artifacts are regenerated that way, no finite-sample guarantee may be claimed for this predictor.

## 7. Explicit non-claims

- No distribution-free finite-sample coverage guarantee.
- No certified 90% probability that any individual interval contains the true value.
- No group-conditional coverage on the served path.
- No claim that the calibration set has been repaired.

What *is* claimed: the interval is empirically calibrated, its construction and provenance are
labelled in every response, and tests prevent the contradictory claim from returning.
