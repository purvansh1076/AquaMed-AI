# Threshold Reconciliation

**Mandate:** establish the provenance of every reported threshold value, and do not assume two values
are interchangeable because they are close. Where the historical record cannot resolve a value, mark
it unresolved rather than inventing a derivation.

---

## 1. Summary

| Value | Reported meaning | Status |
|:--|:--|:--|
| `44.583988` | exact 406th order statistic of absolute residuals | **Reproduced exactly** |
| `44.676646` | interpolated quantile at `k/n = 406/450` | **Reproduced exactly** |
| `45.68` | stored `conformal.q_hat_m3` | **Not derivable — transcription of `44.68`** |
| `25.661027` | normalised XGBoost threshold | **Reproduced exactly** (stored as `25.661`) |
| `45.6798` | historical narrative figure | **Unresolved** |

## 2. Common provenance for all values

| Property | Value |
|:--|:--|
| Model | XGBoost, `backend/data/models/xgb_model.joblib` (SHA-256 `0b320f07…d56`) |
| Evaluation artifact | `backend/data/models/evaluation_results.json` (SHA-256 `a4285bc8…a4d`) |
| Residual array | `\|y − ŷ\|` on the validation partition |
| Residual count | `n = 450` (`dataset.n_val`) |
| Residual units | m³ (volumetric, net irrigation requirement) |
| Area scale | `s(A) = 0.8 + 0.2·clip(A, 0.5, 5.0)`, dimensionless, ≥ 0.9 |
| Significance | `alpha = 0.10` (`confidence_level = 0.90`) |
| Order-statistic index | `k = ceil((n + 1)(1 − alpha)) = ceil(451 × 0.90) = 406` |
| Quantile level | `k / n = 406 / 450 = 0.902222…` |

The residual derivation was performed independently in Phase U8.4 and is recorded in
`docs/audits/phase-u8-4-statistical-honesty-remediation/THRESHOLD_RECONCILIATION.md`. Phase U8.5
re-verified the inputs that matter for interpretation — the stored artifact values, the model
identity, and the arithmetic relations below — and did not re-derive the residual array.

## 3. Per-value detail

### 3.1 `44.583988` — exact order statistic

| Field | Value |
|:--|:--|
| Computation | `np.sort(r)[405]` (0-based) = 406th smallest absolute residual |
| Exact value | `44.58398803710935` |
| Scaling | none |
| Method | discrete order statistic, **not** interpolated |
| Reproducible | **Yes**, exactly |

This is the strict split-conformal threshold for this calibration set. The code implements this
correctly in `finite_sample_order_statistic_index` / `GroupConformalPredictor._compute_conformal_quantile`.

### 3.2 `44.676646` — interpolated quantile

| Field | Value |
|:--|:--|
| Computation | `np.quantile(r, 406/450, method="linear")` |
| Exact value | `44.67664644639759` |
| Scaling | none |
| Method | linear interpolation at the finite-sample level |
| Reproducible | **Yes**, exactly |

This is `44.68` at two decimal places.

### 3.3 `45.68` — the stored value

| Field | Value |
|:--|:--|
| Source | `evaluation_results.json` → `conformal.q_hat_m3` |
| Scaling | none |
| Method | **no candidate method reproduces it** |
| Reproducible | **No** |

Enumerated variants on the same val residuals: exact `44.583988`, linear `44.676646`, `p90`
`44.383902`, `higher` `45.531631`, `lower` `44.583988`, `nearest` `44.583988`, midpoint
`44.630317`. The test split gives `p90 = 44.525677`. None equals `45.68`.

Two facts establish that `45.68` is `44.68` transcribed with a leading-digit error:

1. **Arithmetic gap.** `45.68 − 44.67664644639759 = 1.0033535536` — exactly one unit in the digit
   after `4` (`44.68 → 45.68`).
2. **The sibling value proves the procedure.** `q_norm_m3 = 25.661` reproduces only from the
   XGBoost residuals, and only via the interpolated quantile at `406/450`. The same procedure applied
   to absolute residuals yields `44.676646`, i.e. `44.68`. It is not credible that one stored value
   came from the interpolated procedure and the other from a different one that reproduces nothing.

**Corroboration.** `docs/AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md` already recorded the
interval as `[ŷ − 44.68, ŷ + 44.68]` while describing the same threshold as `45.68`, preserving both
values side by side.

**Decision.** The value is retained unchanged. Artifacts are frozen, the recorded value is the
conservative direction (unscaled test coverage 90.24% vs 90.02% at the exact statistic), and
correcting it would narrow every served interval. It is pinned by tests so it cannot drift.

### 3.4 `25.661027` — normalised threshold

| Field | Value |
|:--|:--|
| Computation | `np.quantile(\|r\| / s(A), 406/450, method="linear")` |
| Exact value | `25.661026818295657` |
| Stored as | `conformal.q_norm_m3 = 25.661` |
| Difference | `2.68 × 10⁻⁵` (pure 3-decimal rounding) |
| Reproducible | **Yes**, to the recorded precision |

The RandomForest reference computed the same way gives `25.306126` (exact order statistic
`25.201495`). The stored `25.661` therefore identifies **XGBoost** unambiguously.

### 3.5 `45.6798` — unresolved

| Field | Value |
|:--|:--|
| Source | narrative documents only (project report, viva answers, speaker notes, slide generator) |
| Artifact | none |
| Reproducible | **No** — no variant, on either split, under any quantile method |
| Nearest candidate | `45.531631` (`method="higher"` on val), still 0.148 away |

**Classification: unresolved due to missing historical evidence.** Every current document now states
the reproduced values and records that `45.6798` cannot be reproduced. It is no longer presented as a
derived quantity anywhere.

## 4. Why the two stored thresholds are not interchangeable

`25.661` and `45.68` differ by 44%. They are different *units*, not two estimates of one quantity:
one is a normalised residual score (dimensionless), the other a physical residual (m³). The normalised
value must be multiplied by `s(A)` to produce a physical margin; the absolute value is already
physical. `THRESHOLD_UNITS_ABSOLUTE` / `THRESHOLD_UNITS_NORMALIZED` and the
`interval_construction` field make this explicit in every response.

## 5. What this document does not do

- It does not change any artifact. `evaluation_results.json` is byte-identical
  (`a4285bc8…a4d`).
- It does not assert that `45.68` is *definitively* proven XGBoost-derived. The **procedure and model**
  are proven (via `q_norm`); the exact authoring step that produced the digit error is not, and is
  recorded as unresolved.
- It does not claim the derived residual array can be recovered from any script in the repository — no
  script writes `q_hat_m3` or `q_norm_m3` (verified by grep); commit `8e7cf9c` appended the block by
  hand.
