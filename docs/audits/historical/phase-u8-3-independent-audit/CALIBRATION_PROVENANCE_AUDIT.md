# AquaMedi AI — Calibration Provenance Audit (U8.3)

**Document ID:** `CALIBRATION_PROVENANCE_AUDIT.md`
**Scope:** trace of `q_hat_m3`, `q_norm_m3`, `confidence_level`, `calibration_sample_size`
from generator to served interval.

---

## 1. Independent Trace

| Stage | File | Finding |
| :--- | :--- | :--- |
| Generator | `app/ml/data_generator.py` | `SyntheticDataGenerator(seed=42).generate_dataset(n_samples=3000)` — deterministic |
| Split | `app/ml/feature_engineering.train_val_test_split(seed=42, 0.70/0.15/0.15, stratify=scenario_type)` | Reproduced **2099 / 450 / 451** |
| RandomForest fit | `app/ml/trainer.train_random_forest(X_train)` | train only, no validation use |
| XGBoost fit | `app/ml/trainer.train_xgboost(...)` | **`eval_set=[(X_val, y_val)]`, `early_stopping_rounds=20`** |
| Metrics | `trainer.run_training_pipeline` | val metrics computed on the same val split |
| Artifact | `_save_artifacts` | writes `dataset.n_val = len(val_df)` = 450 |
| Conformal block | appended by commit `8e7cf9c` | `q_hat_m3: 45.68`, `q_norm_m3: 25.661`, `confidence_level: 0.9` |
| Loader | `conformal_predictor.load_calibration_provenance()` | reads `conformal.*` + `dataset.n_val`, validates each |
| Served | `WaterDemandPredictor.predict()` → singleton `conformal_predictor` | `use_normalized=False`, physical m³ |

---

## 2. Is `dataset.n_val = 450` the calibration partition?

**Size: yes. Identity: yes. Validity: no (for the served model).**

* `n_val = 450` is written as `len(val_df)` in `_save_artifacts`; the artifact and an
  independent regeneration agree exactly (450).
* It is not the train (2099), test (451) or total (3000) size — asserted by
  `test_provenance_sample_size_differs_from_train_and_test_sizes`.
* The conformal practitioner's convention (`AQUAMEDI_AI_MODEL_CARD.md` §5–6,
  `audit_conformal_math.py`) uses this same validation split to compute `q`.
* **But the validation split is also the XGBoost early-stopping set.** The 450 records
  were the observations used to compute the threshold *and* to select the number of
  boosting rounds. Therefore they are **not** a clean conformal calibration set for the
  served model. This is the central provenance defect and is not acknowledged anywhere in
  the U8.2 documentation, which asserts "val is never fitted on" (true for gradient
  updates, misleading for calibration validity).

RandomForest has no early stopping, so for the RF path the same 450 records would be clean.

---

## 3. Confidence level / alpha consistency

`confidence_level = 0.9` in the artifact; `alpha = 1 − 0.9 = 0.10`; `k = ceil(451 × 0.9) = 406`.
`required_calibration_size = 9` and `k ≤ n` (406 ≤ 450). All consistent. The loader rejects
`confidence_level` outside `(0, 1)`; four invalid values are covered by tests.

---

## 4. Is the 406th order statistic computed correctly?

Yes in code — and no in the artifact. Recomputation on the seeded split gives
`s_(406) = 44.583988` for XGBoost, but the artifact stores **45.68**.

---

## 5. Origin of the 45.68 m³ Threshold (resolved)

This audit found decisive evidence that U8.2 missed.

Both artifact values were produced by one procedure — `np.quantile(scores, k/n)` on the
validation split:

| Artifact field | Recorded | Independently recomputed | Agreement |
| :--- | ---: | ---: | :--- |
| `q_norm_m3` | 25.661 | **25.661027** | matches to 4 decimal places |
| `q_hat_m3` | 45.68 | **44.676646** | differs by **+1.003354** |

An exact 4-dp match on the normalized quantile proves the computation path and the data are
identical. The physical value therefore cannot have come from a different procedure or a
different residual vector — it is the same number with the leading digit altered:
**44.68 → 45.68**.

Corroboration: `docs/AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md` records
"`44.68 m³ ≈ 45.68 m³`", preserving both values side by side.

**Effect:** the deployed half-width is 2.25% larger than the calibrated quantile —
conservative, and empirically harmless (XGBoost test coverage 90.24% either way), but it is
a data error, not an intentional safety margin. It also means `q_hat` is not the exact order
statistic (44.583988) *nor* the interpolated quantile (44.676646).

**Status:** unfixed and unfixable within this phase's rules (artifacts must not be
regenerated). Correctly *not* silently "corrected" by U8.2 — but U8.2's diagnosis
("conservative, two explanations possible") understates what the evidence shows.

---

## 6. Comparison of U8.2's Provenance Claims Against Evidence

| U8.2 statement | Audit result |
| :--- | :--- |
| "Calibration size = 450, derived from `dataset.n_val`" | ✅ correct |
| "It is the validation partition" | ✅ correct |
| "It is not the train/test/total size" | ✅ correct, tested |
| "the training pipeline never fits on [val]" | ⚠️ true for gradients, **misleading** — val selected the XGBoost model |
| "`k = 406 ≤ 450`" | ✅ correct |
| "45.68 is conservative, ~2.5% above exact" | ✅ numerically correct; **under-diagnosed** — it is a digit error, provable via `q_norm` |
| "Unknown provenance ⇒ `unverified`, never fabricated 450" | ✅ correct and verified in code + API |

---

## 7. Loader Behaviour (verified)

| Condition | `source` | `sample_size` | Behaviour |
| :--- | :--- | :--- | :--- |
| Valid artifact (real) | `artifact` | 450 | threshold used, `partition="val"` |
| Missing `n_val` | `artifact` | `None` | threshold kept, guarantee `unverified` |
| Missing/invalid `q_hat` | `fallback_default` | `None` | `DEFAULT_Q_HAT_M3`, `unverified` |
| Invalid `confidence_level` | `fallback_default` | `None` | `unverified` |
| Legacy flat key `conformal_q_hat_m3` | `artifact` | from `n_val` | accepted |

No path fabricates a sample count. 85 provenance tests cover these branches.

---

## 8. Provenance Verdict

The **provenance mechanism** is sound and better than what preceded it: the count is
artifact-derived, validated, and honestly degrades to `unverified`.

The **underlying calibration** is weaker than the U8.2 report implies, for two reasons:
the served model's calibration set was used for early stopping (F1), and the stored physical
threshold is a mis-recording of the computed value (F3).
