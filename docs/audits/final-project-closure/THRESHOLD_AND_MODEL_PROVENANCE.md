# Threshold and Model Provenance

**Question:** where does each conformal number come from, which model produced it, and which relationships remain
unproven?

---

## 1. The five values

| Value | Role | Reproduction status |
|---|---|---|
| `44.583988` | Exact 406th order statistic of absolute XGBoost residuals on the 450-record validation split | **Reproduced** (`44.58398803710935`) |
| `44.676646` | Interpolated quantile at `k/n = 406/450` | **Reproduced** (`44.67664644639759`) |
| `45.68` | Stored `conformal.q_hat_m3`, served threshold | **Not derivable** — leading-digit transcription of `44.68` |
| `25.661027` | Area-normalised quantile, `np.quantile(|r|/s(A), 406/450)` | **Reproduced** (`25.661026818295657`); stored as `25.661` |
| `45.6798` | Historical narrative figure in older documents | **Unresolved** — no variant reproduces it |

These are five distinct quantities and no arithmetic relationship is invented between them beyond the documented
one (`45.68 = 44.68` mis-typed).

---

## 2. Reproduction evidence

* **Residual array:** `|y − ŷ|` on the 450-record `val` partition, using the shipped `xgb_model.joblib`.
* **Sample count:** `n = 450`.
* **Quantile level:** `k = ⌈(450+1)·0.90⌉ = 406`, level `k/n = 0.90222…`.
* **Order-statistic index:** 406th smallest (1-based).
* **Units:** m³ (absolute residual) and dimensionless (normalised score).
* **Artifact hash:** `evaluation_results.json` = `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d`.
* **Model identity:** XGBoost, `n_features_in_ = 22`, `n_estimators = 300`, `max_depth = 6`,
  `learning_rate = 0.05`, `subsample = colsample_bytree = 0.8`, `reg_alpha = 0.1`, `reg_lambda = 1.0`,
  `best_iteration = 120`.

The residual derivation was performed in Phase U8.4; this closure re-verified the stored values, model identity,
sample count and the arithmetic, and did not re-run a fourth independent derivation. The reproduction record is
`docs/audits/phase-u8-4-statistical-honesty-remediation/THRESHOLD_RECONCILIATION.md`.

### Why `45.68` is treated as a transcription of `44.68`

`45.68 − 44.67664644639759 = 1.0033535536`, exactly one unit in the units digit. Enumerated variants on the same
residuals give `44.583988` (exact/lower/nearest), `44.676646` (linear), `44.383902` (`p90`), `45.531631`
(`higher`), `44.630317` (midpoint), and `44.525677` on the test split — none equals `45.68`. The sibling stored
value `q_norm = 25.661` reproduces exactly from the same procedure, which shows the procedure ran on the XGBoost
residuals and that the absolute result was `44.68` at two decimals.

**The exact provenance is still marked unresolved:** the moment the digit was typed is not observable, and the
authoring script that wrote the `conformal` block does not exist in the repository (commit `8e7cf9c` hand-appended
it). The value is retained because artifacts are frozen and it errs conservative.

---

## 3. Model identity matrix

| Role | Model | Evidence |
|---|---|---|
| Selected by the **current** trainer policy (`trainer.select_best_model`, validation MAE only) | **RandomForest** | validation MAE 17.794 vs XGBoost 18.817; the test split is no longer consulted during selection (`test_split_used_for_selection = false` in new runs) |
| Provenance of `best_model` in the **shipped** artifact | **RandomForest**, chosen under the superseded test-MAE rule | `evaluation_results.json` `best_model = "RandomForest"`; test MAE 17.486 vs XGBoost 18.631. The shipped file carries **no** `selection` block, so it cannot evidence the validation rule |
| Actually served by the runtime | **XGBoost** | `predictor` loads `xgb_model.joblib`; every served prediction and interval is XGBoost |
| Produced the normalised calibration threshold | **XGBoost** | `25.661027` reproduced; RandomForest value would be `25.306126` |
| Produced the absolute stored threshold | **Unresolved** | `45.68` reproduces for neither model; nearest viable story is XGBoost `44.68` transcription |

**The served model is not the model the selection rule chose, and this is not silently switched.** The discrepancy is
disclosed in the model card and the U8.5 provenance report.

**A note on which rule the artifact proves.** `evaluation_results.json` was written before model selection was moved
off the test split, so:

* its `best_model` field was produced by the **superseded** test-MAE rule;
* it contains **no** `selection` object — no `criterion`, no `selection_split`, no
  `test_split_used_for_selection` flag — and therefore cannot be cited as evidence that the corrected
  validation-MAE policy was applied;
* the two rules happen to agree on these artifacts (RandomForest wins on validation *and* on test), so the
  recorded value is not misleading, but the agreement is a coincidence of this split, not a proof.

Only a run of the corrected `scripts/train_models.py` produces the `selection` metadata described in the trainer
docstring. Until the artifacts are regenerated under pinned library versions, the artifact-level provenance is
"RandomForest, legacy test-MAE rule" and the code-level policy is "RandomForest, validation MAE" — stated
separately, as above, rather than conflated.

If the selection rule were honoured, every interval would need recalibration: RandomForest gives
`q_hat = 44.484181` (exact) and `q_norm = 25.306126`. Mixing an XGBoost-calibrated threshold with a RandomForest
prediction is invalid, which is one reason the served model is left unchanged.

---

## 4. Coverage measurements

On the 451 held-out test records:

| Construction | XGBoost (served) | RandomForest (selection rule) |
|---|---|---|
| `ŷ ± 45.68` (unscaled) | **407/451 = 90.24%** | 405/451 = 89.80% |
| `ŷ ± 45.68 · s(A)` (served) | **439/451 = 97.34%** | 441/451 = 98.00% |
| `ŷ ± 25.661 · s(A)` (normalised) | 90.24% | — |
| `ŷ ± 44.583988` (exact statistic) | 406/451 = 90.02% | — |

The historical `408/451 = 90.47%` figure is **not reproducible** and is replaced by 407/451 unscaled and 439/451
area-scaled in every current document.

Coverage above the 90% target reflects a deliberately conservative margin (area scaling), not a proof of validity.
RandomForest differences of 0.4–0.7 percentage points are within sampling noise at n = 451 and are not evidence
that either model is better calibrated.

---

## 5. Statements that must not be made

* "The interval is guaranteed to contain the true requirement 90% of the time." — no finite-sample guarantee is
  established.
* "`q_hat = 45.68` is the exact conformal quantile." — it is not; the exact statistic is 44.583988.
* "`45.68` definitely came from XGBoost." — provenance is unresolved, though the sibling value strongly supports it.
* "The served model is the best model." — the trainer's rule selected RandomForest; XGBoost is served for
  continuity and calibration pairing.
* "The 97.34% coverage proves conservative validity." — it is one measurement on one synthetic split.

Each of these is contradicted explicitly in the model card, project report, viva answers and API reference.
