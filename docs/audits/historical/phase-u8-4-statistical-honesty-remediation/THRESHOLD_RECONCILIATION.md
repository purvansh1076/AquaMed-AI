# Threshold Reconciliation (F3)

**Mandate:** do not assume `45.68` is a transcription error until independently proven; reproduce every
reported figure and record its derivation.

All numbers below were recomputed in this phase from the unmodified artifacts:
`data/models/xgb_model.joblib`, `data/models/rf_model.joblib`, `data/models/encoders.joblib`,
`data/models/evaluation_results.json`, and a regenerated `SyntheticDataGenerator(seed=42)
.generate_dataset(n_samples=3000)` split with `train_val_test_split(df, seed=42)`.

---

## 1. Common derivation for every figure

| Item | Value |
|:--|:--|
| Source artifact | `backend/data/models/evaluation_results.json` (SHA-256 `a4285bc8…`, unchanged) |
| Model | XGBoost (`xgb_model.joblib`, loaded through `trainer.load_model`, which restores `base_score`) |
| Residual array | `|y_val − ŷ_val|`, **absolute** residuals, no squaring, no normalisation unless stated |
| Sample count | `n = 450` (`dataset.n_val`), reproduced exactly |
| Residual units | m³ per day |
| Normalisation (where applied) | `s(A) = 0.8 + 0.2 · clip(farm_area_ha, 0.5, 5.0)` |
| α (miscoverage) | `0.10`; nominal level `0.90` |
| Order-statistic index | `k = ceil((n + 1)(1 − α)) = ceil(451 × 0.9) = 406` |
| Quantile level | `k/n = 406/450 = 0.9022222…` |
| Sorting / indexing | ascending `np.sort`; 1-based statistic `s_(k)` read as 0-based `sorted[k−1]` |

## 2. Figure-by-figure reconciliation

| Figure | Reproduced value | Derivation | Verdict |
|:--|--:|:--|:--|
| **44.583988** | `44.58398803710935` | exact 406th smallest absolute residual, `np.sort(r)[405]` | **reproduced exactly**. This is the strict split-conformal threshold |
| **44.676646** | `44.67664644639759` | `np.quantile(r, 406/450, method="linear")` | **reproduced exactly**. Interpolated quantile at the finite-sample level |
| **45.68** | `45.68` (artifact only) | no derivation reproduces it | **artifact transcription**, see §3 |
| **25.661027** | `25.661026818295657` | `np.quantile(r / s(A), 406/450, method="linear")` | **reproduced exactly**; artifact stores `25.661` (3 dp) |
| **recorded `q_norm_m3` = 25.661** | `25.661` vs `25.661027` | same as above, rounded to 3 decimals; difference `2.7 × 10⁻⁵` | **exact match to recorded precision** |

Supporting statistics (m³, absolute residuals):

| Split | n | mean | median | p90 | max |
|:--|--:|--:|--:|--:|--:|
| val | 450 | 18.817131 | 11.079177 | 44.383902 | 167.105708 |
| test | 451 | 18.631269 | 10.159195 | 44.525677 | 144.657673 |

`np.quantile(r, 0.90)` on val is `44.383902`, so the recorded value is **not** a plain 90th percentile.
`p90` of the test residuals is `44.525677` — also not `45.68`.

## 3. Why this is a transcription error and not a different array

Three independent checks, in increasing strength:

1. **No candidate array or method produces `45.68`.**
   Enumerated variants on the val split: exact (`44.583988`), linear (`44.676646`), `p90`
   (`44.383902`), `higher` (`45.531631`), `lower` (`44.583988`), `nearest` (`44.583988`), `midpoint`
   (`45.057809`), `sqrt(quantile(r²))` (`44.677533`). The same variants on the test split and the train
   split also fail. The nearest is `45.5316`, off by `0.148`.

2. **The two recorded thresholds are not independent.** `q_norm = 25.661` is only producible by the
   *interpolated* quantile at level `406/450` on `|r| / s(A)` (exact order statistic gives `25.621350`).
   Both stored numbers therefore came from **one** run of **one** procedure: `np.quantile(..., k/n)`.

3. **That same procedure on absolute residuals gives `44.676646`, i.e. `44.68` at two decimals.** The
   recorded `45.68` differs by `+1.003354` — exactly one unit in the leading digit after `4`
   (`44.68 → 45.68`). Corroboration: `docs/AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md:125`
   already wrote "`44.68 m³ ≈ 45.68 m³`", preserving both values side by side.

**Conclusion:** the recorded `q_hat_m3 = 45.68` is a leading-digit mis-recording of `44.68`.
The value `45.6798` that appears in several narrative documents is **not reproducible** by any variant
(closest candidate `45.5316`), so its own provenance is **unresolved** and it should not be quoted as a
computed statistic.

## 4. Effect of the discrepancy (measured, not estimated)

| Interval | Test coverage |
|:--|--:|
| `ŷ ± 45.68` (recorded) | 90.24% (407/451) |
| `ŷ ± 44.583988` (exact statistic) | 90.02% (406/451) |
| `ŷ ± 44.676646` (interpolated) | 90.24% (407/451) |

The recorded value is **conservative by 0.22 percentage points** relative to the exact statistic and
identical in coverage to the interpolated one. It is not an under-covering error.

## 5. Decision: do not modify the artifact

`evaluation_results.json` is left byte-identical (SHA-256 `a4285bc8…` before and after this phase).
Rationale:

- Artifacts are evidence. Editing a recorded number to match a recomputation destroys the audit trail.
- The error is in the conservative direction; correcting it would *narrow* the served interval.
- A correct fix must be produced by the pipeline that computes it, not hand-edited — which means an
  authorized artifact regeneration after the four-partition redesign.

The discrepancy is pinned by tests so it cannot drift silently:

- `test_served_threshold_is_conservative_relative_to_exact_order_statistic` (> exact, < 5% above)
- `test_recorded_threshold_is_pinned_and_conservative` (`45.68`, `25.661`, > `44.583988`, and
  `|q_hat − q_norm| > 1`)
- `test_served_threshold_is_conservative_relative_to_exact_order_statistic` also guards the unit split

## 6. Unresolved items carried forward

| Item | Status |
|:--|:--|
| `45.6798` quoted in narrative docs | **unresolved** — no derivation reproduces it |
| The exact moment `44.68 → 45.68` was typed | unobserved; the block was hand-appended in commit `8e7cf9c` ("honesty fixes"), which touched `conformal_predictor.py` (+36) and `evaluation_results.json` (+5) together, and **no script in the repository writes these keys** (verified by grep) |
| Whether the *4-dp* true value was `44.6766` or `44.5839` in the author's source run | the `q_norm` match favours the interpolated `44.676646`, but the authoring run itself is not recoverable |
