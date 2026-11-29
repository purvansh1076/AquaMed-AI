# Calibration-Validity Correction (F1)

**Question:** is the deployed conformal calibration statistically valid?
**Answer:** No formal validity is established, and that is now what the code says.

---

## 1. Confirmed facts — the training implementation

Read from `backend/app/ml/trainer.py` (unmodified in this phase):

```python
XGB_PARAMS = {
    ...
    "early_stopping_rounds": 20,
    "eval_metric": "rmse",
}

def train_xgboost(X_train, y_train, X_val, y_val, params=None):
    model.fit(
        X_train,
        y_train,
        eval_set=[(X_val, y_val)],
        verbose=False,
    )
    best_iter = getattr(model, "best_iteration", p["n_estimators"])
```

And the pipeline:

```python
train_df, val_df, test_df = train_val_test_split(df, seed=seed)
...
xgb_model, xgb_time = train_xgboost(X_train, y_train, X_val, y_val, params=xgb_params)
```

| Claim | Status | Evidence |
|:--|:--|:--|
| `X_val`, `y_val` are supplied through `eval_set` | **confirmed** | `eval_set=[(X_val, y_val)]` |
| Early stopping is enabled | **confirmed** | `early_stopping_rounds = 20` |
| The validation split determines model selection, including the iteration | **confirmed** | `best_iteration` is read from the fitted model; retained trees are those selected on `val` |
| The same split is used for residual-based calibration | **confirmed** | `dataset.n_val = 450` is the calibration size read by `load_calibration_provenance` |

**Consequence.** Residuals `|y_val − ŷ_val|` are computed from a model that was *selected* using those
same records. Split conformal validity requires the calibration scores to be exchangeable with the test
point *given the fitted predictor*; when the predictor's stopping point was chosen on the calibration
records, that premise is not met. Nothing about the arithmetic is wrong — the interval is still
well-defined and empirically conservative — but the *theorem* does not apply.

## 2. Reproduced empirical result (not a guarantee)

On the 451 held-out test records (`backend/data/models/evaluation_results.json`, unmodified):

| Interval | Coverage | Count |
|:--|--:|:--|
| `ŷ ± 45.68` (recorded threshold, unscaled) | 90.24% | 407 / 451 |
| `ŷ ± 44.583988` (exact 406th order statistic) | 90.02% | 406 / 451 |
| `ŷ ± 45.68 · s(A)` (**served**) | **97.34%** | 439 / 451 |
| `ŷ ± q_norm · s(A)` (normalised path) | 90.24% | 407 / 451 |

The served interval is ~7 points above target. That is consistent with a deliberately conservative
margin, and it is also consistent with selection-contaminated calibration. **The measurement cannot
distinguish the two**, which is precisely why no guarantee may be claimed.

## 3. Wording that was corrected

| Location | Before | After |
|:--|:--|:--|
| `conformal_predictor.py` module docstring | "the held-out *validation* split … which the training pipeline **never fits on**" | "the *validation* split … **not** an untouched calibration set"; documents `eval_set` + `early_stopping_rounds`, "selection-contaminated", and the four-partition target |
| `conformal_predictor.py` outputs list | "Guaranteed 90% confidence lower and upper bounds" | "Empirical 90% target prediction interval" |
| `conformal_predictor.py` | "Distribution-free finite-sample coverage guarantees" | "Calibration provenance and statistical-status metadata" |
| `group_conformal.py` module docstring | "Provides distribution-free finite-sample prediction intervals" | states area-normalised construction and that no guarantee is claimed for artifact-derived calibration |
| `group_conformal.py` class docstring | "with strict finite-sample guarantees" | "with explicit statistical status" + early-stopping exposure |
| `agronomy_routes.py` endpoint description | "Produces mathematically guaranteed 90% confidence lower and upper bounds" | "empirical 90% target prediction interval … No distribution-free finite-sample guarantee is claimed" |

`never fits on` / `never fitted on` no longer appear in `trainer.py` or `conformal_predictor.py`, and a
test asserts both.

## 4. Metadata that now distinguishes the two cases

`guarantee_status` states the statistical claim; `method` only describes the construction.

| `guarantee_status` | Meaning |
|:--|:--|
| `nominal_exchangeability_assumed` | Caller supplied the calibration arrays explicitly (`provenance_source == "explicit"`). The caller owns the exchangeability premise. **Never** used for artifact-derived calibration. |
| `empirical_calibration_model_selection_exposed` | Artifact-derived, normalised construction. Empirically calibrated; **no** formal guarantee; selection exposure is recorded. |
| `heuristic_area_scaled_no_finite_sample_guarantee` | Artifact-derived, area-scaled absolute residuals. The served path. No formal guarantee. |
| `unverified` | Calibration size unknown, or the group component was never calibrated in-process. |
| `unavailable` | Threshold invalid, or `n < minimum_calibration_size(0.90) = 9`. |

A new field carries the exposure explicitly:

| `calibration_selection_exposure` | Meaning |
|:--|:--|
| `val_split_used_for_model_selection` | artifact-backed; the split also performed early stopping |
| `none_declared` | calibration arrays passed in explicitly |
| `unknown` | provenance could not be loaded |

Because the normalised artifact path is no longer labelled `nominal_exchangeability_assumed`, the label
can no longer conceal model-selection exposure. A regression test pins this
(`test_artifact_backed_normalised_path_is_empirical_not_nominal`).

## 5. The statistically sound partition (documented, not implemented)

This is now recorded in the `conformal_predictor.py` docstring and in the model card:

1. **Training data** — gradient fitting only.
2. **Model-selection / early-stopping data** — iteration and hyper-parameter choice.
3. **Untouched calibration data** — residual quantile only.
4. **Independent final test data** — coverage measurement only.

Implementing it changes the fitted model and the persisted threshold, i.e. it is retraining plus artifact
regeneration. It is **not** authorized in this phase and was not attempted. Until it is done, the honest
statement about this system is: *empirically calibrated, no formal finite-sample guarantee.*
