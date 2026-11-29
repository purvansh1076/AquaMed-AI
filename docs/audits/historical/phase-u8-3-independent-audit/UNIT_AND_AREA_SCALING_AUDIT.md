# AquaMedi AI — Unit and Area Scaling Audit (U8.3)

**Document ID:** `UNIT_AND_AREA_SCALING_AUDIT.md`
**Method:** dimensional analysis plus reproduction of both reported coverage figures.

---

## 1. Definitions in Source

```
s(A) = 0.8 + 0.2 * max(0.5, min(5.0, A))        # conformal_predictor, group_conformal
half_width = threshold * s(A)
lower = max(0, ŷ - half_width)        upper = ŷ + half_width
```

* `A` — farm area in **hectares** (parameter `farm_area_ha`, range `[0.05, 100]` in the API).
* `clamp(A, 0.5, 5.0)` ∈ `[0.5, 5.0]` so `s(A)` ∈ **[0.9, 1.8]**, dimensionless.
* `ŷ` — m³. `half_width` therefore carries the units of `threshold`.

| Path | Score calibrated | Threshold units | `threshold_units` label | Interval |
| :--- | :--- | :--- | :--- | :--- |
| Served | `|r|` in m³ | m³ | `m3_absolute_residual` | `ŷ ± q_hat·s(A)` |
| Normalized / group | `|r|/s(A)` in m³ | m³ | `m3_area_normalized_residual` | `ŷ ± q_norm·s(A)` |

Both thresholds are m³-valued and both are multiplied by the same dimensionless `s(A)`, so
**both are dimensionally valid** and both produce m³ bounds. They are *not* numerically
interchangeable: 25.661 vs 45.68 differ by 44%.

---

## 2. The Seven Required Transformations

1. **Normalized residuals** — `scores = res / clip(scales, 1e-6, None)` in `calibrate()`.
2. **Normalization scale** — `s(A)`, the same formula as the served path (verified identical
   by inspection of both modules).
3. **Fixed or sample-dependent?** Sample-dependent via parcel area; bounded `[0.9, 1.8]`.
4. **Denormalization** — multiplication by `s(A)` at prediction time (not division).
5. **Scaling before or after?** After: the quantile is taken on normalized scores, then
   rescaled for the query point.
6. **Double scaling?** **No.** `test_area_scale_is_applied_exactly_once` asserts
   `width == 2·threshold·s(A)` (not `s(A)²`) at A ∈ {0.5, 1, 2.5, 5}, and the live endpoint
   confirms it: at `A = 1.2` (s = 1.04), `q_hat = 45.68` → half-width 47.507, and the
   response shows `75.0 → 122.51` (`122.51 − 75.0 = 47.51`). ✅
7. **Same scale as production?** Yes — identical constant and clip bounds in both modules.

---

## 3. Reproduction of the Reported Coverage

Regenerated the seeded split (2099/450/451), loaded the committed models, no retraining.

| Interval rule | Coverage (test n=451) |
| :--- | ---: |
| `ŷ ± 45.68·s(A)` — **served** | **97.34%** ✅ matches U8.2 |
| `ŷ ± 25.661·s(A)` — normalized | **90.24%** ✅ matches U8.2 |
| `ŷ ± 44.676646·s(A)` (interp) | 97.34% |
| `ŷ ± 25.621350·s(A)` (exact order stat) | 90.24% |
| `ŷ ± 45.68` (unscaled) | 90.24% |
| `ŷ ± 44.583988` (exact, unscaled) | 90.02% |

RandomForest reference: `45.68·s(A)` → 98.00%, `45.68` → 89.80%, normalized → 89.80%.

---

## 4. Is Either Figure a Formal Guarantee?

**Served, area-scaled: NO.**

`q_hat` is a quantile of `|r|`. The interval applies `·s(A)`, a factor the calibration
procedure never evaluated. Split-conformal validity requires the test statistic and the
calibrated statistic to be the same function; multiplying by `s(A) ≠ 1` breaks that
mapping. The 97.34% is an **empirical measurement on one synthetic split**, and it is
conservative — the factor inflates coverage, it does not deflate it. But it is not a
finite-sample guarantee, and the code correctly says so
(`heuristic_area_scaled_no_finite_sample_guarantee`).

Note also `s(A) ≥ 0.9`, so for small parcels the interval can be *narrower* than `q_hat`;
coverage is not even uniformly monotone in area.

**Normalized, area-scaled: the construction is valid, the guarantee is not established here.**

`ŷ ± q_norm·s(A)` is the correct normalized split-conformal interval (Lei et al., 2018) for
score `|r|/s(A)`, and its 90.24% is nominal rather than inflated. But the calibration labels
used in this repository (the 450 validation records) were also used for XGBoost early
stopping, so the exchangeability premise fails for the served model — see
`CONFORMAL_STATISTICAL_AUDIT.md` §4.2. The method is right; the calibration set is
contaminated.

---

## 5. Unit-Basis Isolation

| Check | Result |
| :--- | :--- |
| Does the served path ever read `q_norm`? | **No** — `use_normalized=False` selects `q_hat`; `threshold` property guarantees one source |
| Does `group_conformal` feed production? | **No** — zero importers outside its own module and tests |
| Can a normalized threshold leak into the physical path? | Only by explicitly constructing `ConformalPredictor(use_normalized=True)` — not done in any app module |
| Are units exposed at runtime? | **Yes** — `threshold_units`, `interval_construction`, `area_scale_factor` on every response |

U8.2's "Option B — safe isolation" is correctly implemented.

---

## 6. Verdict

Dimensionally sound. Scaling applied exactly once. Both reported coverage figures reproduce
to the second decimal. Neither figure constitutes a formal finite-sample guarantee for the
served interval, and the code now says so — except in the legacy `method` string, which is
the finding recorded in `API_AND_FRONTEND_AUDIT.md`.
