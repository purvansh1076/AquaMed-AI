# Artifact Integrity Report

**Method:** SHA-256 computed before the closure review and again after all inspection, testing and documentation
writing. No artifact was opened in write mode, retrained, re-serialized, re-calibrated or replaced.

---

## 1. Primary model artifacts

| Artifact | SHA-256 (before) | SHA-256 (after) | Status |
|---|---|---|---|
| `backend/data/models/xgb_model.joblib` | `0b320f0730fa4c57863a4435c40139fa433cd248cd2991f915a5a657efd97d56` | identical | **Unchanged** |
| `backend/data/models/rf_model.joblib` | `84d37e0d80cf37aa058acaec4fef850c90a10f6c80000d260bebc14dadd11d75` | identical | **Unchanged** |
| `backend/data/models/encoders.joblib` | `bdaa3f8e9332242e49d5feee737ada7d908ef89f8adcadce5d5cbaf1b9fa32dd` | identical | **Unchanged** |
| `backend/data/models/evaluation_results.json` | `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d` | identical | **Unchanged** |

`evaluation_results.json` lives under `backend/data/models/`, not `backend/data/`.

---

## 2. Supporting evaluation artifacts

| Artifact | SHA-256 | Status |
|---|---|---|
| `baseline_metrics_phase_b.json` | `32b08ef9e1e07e72a4a6410afed7e495247c5a1278528be2b94a40fdc8700350` | Unchanged |
| `data_leakage_audit_phase_b.json` | `df6c32e8a8d216a67a76ae1ad3cec308ead768720fe1173523ab002ffe855c6b` | Unchanged |
| `allocation_strategy_comparison_phase_c.json` | `c914b4354f54c8c0b8e33319a746de83f95a473f3ce6fe29cf4fa7d66f94be2b` | Unchanged |
| `phase_d_simulation_results.json` | `a27fb4434c21dd5722fd08bb004978ca157255af7dcbb82bdf0f7b3096c87b6f` | Unchanged |
| `phase_e_repeated_cv.json` | `6e1ab5a31c1e85ca9542f15d96b85419738c1ce5823b9124b45ffacc9107f20f` | Unchanged |

---

## 3. Git-level confirmation

```
git status --porcelain -- backend/data
(no output)
```

No tracked data or model file is modified, deleted or added. There is no index change and no stash.

---

## 4. Artifact contents used by this review (read-only)

`evaluation_results.json`:

```
best_model       = "RandomForest"       (test MAE 17.486 vs XGBoost 18.631)
conformal        = { q_hat_m3: 45.68, q_norm_m3: 25.661, confidence_level: 0.9 }
dataset          = { n_total: 3000, n_train: 2099, n_val: 450, n_test: 451 }
```

> **Provenance note.** `best_model` was written by the trainer's *superseded* test-MAE rule, and this file
> contains **no** `selection` block — no `criterion`, no `selection_split`, no `test_split_used_for_selection`.
> It therefore does not evidence the corrected validation-MAE policy, even though that policy selects the same
> model on these artifacts (validation MAE 17.794 vs 18.817). See `THRESHOLD_AND_MODEL_PROVENANCE.md` §3.

`xgb_model.joblib` (inspected via load, not modified):

```
n_features_in_      = 22
n_estimators        = 300
max_depth           = 6
learning_rate       = 0.05
subsample           = 0.8
colsample_bytree    = 0.8
reg_alpha           = 0.1
reg_lambda          = 1.0
best_iteration      = 120
best_score          = 29.57775911840757   (= recorded XGB val RMSE)
```

---

## 5. Explicit non-actions

| Action | Performed? |
|---|---|
| Retraining | No |
| Hyper-parameter change | No |
| Regenerating `evaluation_results.json` | No |
| Rewriting `q_hat_m3` from 45.68 to 44.676646 | No (would replace model metadata) |
| Re-serializing any `.joblib` | No |
| Switching the served model to RandomForest | No |
| Deleting or moving candidate model directories | No |

---

## 6. Changes that would require separate authorization

| Change | Why it is blocked |
|---|---|
| Four-way split + retrain | Alters the trained model and all reported metrics |
| Regenerate `evaluation_results.json` with pipeline-emitted `conformal` block | Replaces a model artifact and changes every served interval width |
| Serve RandomForest instead of XGBoost | Changes runtime behaviour and requires RandomForest-specific recalibration |
| Recompute `q_hat_m3 = 44.676646` | Narrows intervals; changes the recorded threshold |

Each is documented as future work in `SCIENTIFIC_LIMITATIONS_AND_FUTURE_WORK.md`.
