# AquaMedi AI — Calibration Provenance and Units (U8.2)

**Document ID:** `CALIBRATION_PROVENANCE_AND_UNITS.md`
**Resolves:** D1 (calibration sample-size provenance), D3 (normalized vs physical units)
**Date:** November 28, 2026

---

## 1. D1 — Where the calibration count comes from

### 1.1 Pipeline trace

| Stage | Location | What it establishes |
| :--- | :--- | :--- |
| Data generation | `backend/app/ml/data_generator.py` (`SyntheticDataGenerator(seed=42).generate_dataset(n_samples=3000)`) | Deterministic synthetic corpus, 3000 rows |
| Split | `feature_engineering.train_val_test_split(seed=42, 0.70/0.15/0.15)` | **2099 train / 450 val / 451 test** |
| Fitting | `app/ml/trainer.run_training_pipeline` | Fits on **train only**; `val` is never fitted on |
| Calibration | `scripts/audit_conformal_math.py`, documented in `AQUAMEDI_AI_MODEL_CARD.md` §5–6 | `val` absolute residuals → 90% non-conformity quantile |
| Persistence | `backend/data/models/evaluation_results.json` | `conformal.q_hat_m3 = 45.68`, `q_norm_m3 = 25.661`, `confidence_level = 0.9`, `dataset.n_val = 450` |

### 1.2 Established facts

* **Calibration size = 450.** It is the validation partition, recorded in the artifact's
  own `dataset.n_val`.
* It is **not** the training size (2099), **not** the test size (451), **not** the total
  (3000). This distinction is asserted by
  `test_provenance_sample_size_differs_from_train_and_test_sizes`, which reads the
  artifact and checks all four.
* `k = ceil(451 × 0.90) = 406 <= 450`, so a finite threshold exists.
* The count and the threshold do refer to the same procedure and dataset: the model card,
  the consistency audit and `audit_conformal_math.py` all describe the same validation-split
  quantile.

### 1.3 What could NOT be established

The artifact records **no** `n_cal` field and no units field. `n_val = 450` is strong
but indirect evidence: it proves the *size of the partition used*, not that the exact
406th order statistic was used to produce 45.68 (see `CONFORMAL_STATISTICAL_VALIDATION.md` §3.1,
where the exact recomputation gives 44.584).

### 1.4 Implementation

`load_calibration_provenance()` in `backend/app/ml/conformal_predictor.py`:

* reads and validates `q_hat_m3` (finite, > 0), `q_norm_m3`, `confidence_level ∈ (0,1)`,
  and `dataset.n_val` (positive integer);
* returns `source = "artifact"` with `partition = "val"` only when the threshold is valid;
* returns `source = "fallback_default"`, `sample_size = None`, `partition = None` on any
  validation failure — **it never substitutes 450**.

Covered by 85 tests in `backend/tests/test_conformal_calibration_provenance.py`:
valid artifact, missing artifact, missing `n_val`, legacy flat key, invalid threshold
(`None`, `0`, negative, `inf`, `nan`, non-numeric), invalid confidence (`0`, `1`, `1.5`, `-0.2`),
missing conformal block, unknown-size behaviour, and the `n ∈ {0,1,5,8,9}` insufficiency matrix.

### 1.5 Behaviour when provenance is unknown

Per the mandate, an unknown count must not become an invented count:

| Condition | `calibration_sample_size` | `status` | `guarantee_status` | Bounds |
| :--- | :--- | :--- | :--- | :--- |
| Artifact valid, `n = 450` | `450` | `SUCCESS` | path-dependent (see below) | finite |
| Artifact valid, `n_val` absent | `null` | `SUCCESS` | `unverified` | finite |
| Artifact missing/invalid | `null` | `SUCCESS` | `unverified` | finite (documented default threshold) |
| `n < required` | `n` | `INSUFFICIENT_CALIBRATION_DATA` | `unavailable` | `0.0` / `null` |
| Threshold non-finite/non-positive | `n` | `INSUFFICIENT_CALIBRATION_DATA` | `unavailable` | `0.0` / `null` |

The artifact-derived threshold is preserved and remains operationally usable in every
row where bounds are finite; only the *guarantee claim* is withheld.

---

## 2. D3 — Normalized vs physical units

### 2.1 The two score definitions

| | Served path | Group / research path |
| :--- | :--- | :--- |
| Code | `ConformalPredictor(use_normalized=False)` | `ConformalPredictor(use_normalized=True)`, `GroupConformalPredictor` |
| Score | `|y - ŷ|` | `|y - ŷ| / s(A)` |
| Threshold | `q_hat = 45.68` | `q_norm = 25.661` (artifact) / 25.621 (recomputed) |
| `threshold_units` | `m3_absolute_residual` | `m3_area_normalized_residual` |
| Interval | `ŷ ± q_hat · s(A)` | `ŷ ± q_norm · s(A)` |
| `interval_construction` | `absolute_residual_x_area_scale` | `normalized_residual_x_area_scale` |
| Guarantee label | `heuristic_area_scaled_...` | `nominal_exchangeability_assumed` |

Both thresholds are **m³-valued** (the scale `s(A)` is dimensionless), so the two are
dimensionally compatible but **statistically different**: using `q_norm` where `q_hat`
is expected narrows every interval by ~44%.

### 2.2 Transformation audit (the seven required questions)

1. **How are normalized residuals calculated?** `scores = |y - ŷ| / clip(s(A), 1e-6, None)`
   in `GroupConformalPredictor.calibrate`.
2. **What normalization scale is used?** `s(A) = 0.8 + 0.2 · clamp(A_ha, 0.5, 5.0)`,
   identical to the served path.
3. **Is the scale fixed or sample-dependent?** Sample-dependent, via parcel area `A`;
   bounded to `[0.9, 1.8]`.
4. **How does the served predictor convert to physical units?** Multiplication by `s(A)`
   at prediction time: `half_width = threshold · s(A)`, applied to the m³ point prediction.
5. **Is area scaling applied before or after interval construction?** After — the
   calibrated quantile is computed on already-normalized scores, then rescaled.
6. **Is any scaling applied twice?** No. `test_area_scale_is_applied_exactly_once` asserts
   `width == 2 · threshold · s(A)` (not `s(A)²`) for areas 0.5/1/2.5/5.0.
7. **Does the group predictor use the same scale as production?** Yes — identical formula,
   verified by inspection and by `test_normalised_thresholds_are_physically_reconstructible`,
   which confirms `q_norm · s(1.0) ≈ 25.66 m³` and that it differs from 45.68.

### 2.3 Decision: Option B — safe isolation

**Option A (physical-unit integration) was rejected.** A valid conversion exists in
principle (`q_phys(A) = q_norm · s(A)`), but adopting it for the served path would
change every production interval width by ~44% and contradict Branch B's served-model
honesty work. It would also require the served threshold to be re-derived from the
normalized score, which cannot be done without either regenerating the artifact or
rewriting the deployed calibration — both out of scope and both explicitly forbidden.

**Option B was adopted:**

* `GroupConformalPredictor` remains a research/validation component and is **not** imported
  by `predictor.py` or `scenario_service.py` (verified: no production importer exists).
* Its unit basis is now explicit in code and in every returned payload.
* A validated conversion is nonetheless demonstrated and tested, so a future integration
  has a proven starting point.
* The global marginal path stays on the artifact-derived physical threshold, clearly
  identified as global marginal fallback with no group-conditional claim.

Evidence backing the rejection of a naive merge: at unit area the normalized threshold
reproduces 25.66 m³ whereas the served threshold is 45.68 m³; substituting one for the
other would silently narrow intervals by 44% while continuing to display "90%".

---

## 3. Group-conditional claims

`group_conditional_guarantee = true` now means **only** "the interval was calibrated on
the group's own scores". The interpretation string states explicitly that this is not a
proof of conditional coverage and holds only under within-group exchangeability with a
representative calibration set. `min_group_size` is documented as a practical heuristic.
Groups below it fall back to the global quantile with
`fallback_reason = INSUFFICIENT_GROUP_SAMPLE_SIZE` and
`group_conditional_guarantee = false`.
