# Statistical Validity and Calibration

**Question:** what exactly does the interval mean, what status can it report, and where is that status enforced?

---

## 1. Pipeline anatomy

| Stage | Implementation | Detail |
|---|---|---|
| Gradient fitting | `trainer.train_xgboost` | Fitted on the 2,099 training records only |
| Model selection | `eval_set=[(X_val, y_val)]`, `early_stopping_rounds = 20` | Retained `best_iteration = 120`; the validation split therefore **selects the model** |
| Calibration | `conformal_predictor` | Quantile of `|y − ŷ|` over the same 450 validation records |
| Serving | `predictor.predict_water_demand` → `conformal_predictor.predict_interval` | Absolute-residual threshold × `s(A)` |
| Reporting | `guarantee_status`, `calibration_selection_exposure`, `calibration_source` | Status is derived, never asserted by hand |

Because stages 2 and 3 share records, the exchangeability premise of split conformal prediction does **not** hold
for the served model. The module documents this in its docstring and in the constant comment for
`DEFAULT_Q_HAT_M3`, and no code path claims otherwise.

A statistically sound configuration needs four disjoint partitions:

1. training — gradient fitting;
2. model-selection / early stopping — iteration choice;
3. untouched calibration — residual quantile only;
4. independent test — coverage measurement only.

Until (2) and (3) are distinct **and** the artifacts are regenerated, no finite-sample guarantee may be claimed.
That work requires retraining and is outside this authorization.

---

## 2. Status machine

Constants live in `backend/app/ml/conformal_predictor.py`; the union in `frontend/src/types/api.ts` is identical.

| Status constant | Wire value | Meaning |
|---|---|---|
| `GUARANTEE_NOMINAL` | `nominal_exchangeability_assumed` | Caller both supplied calibration arrays **and** attested independence |
| `GUARANTEE_EXPLICIT_UNCERTIFIED` | `empirical_calibration_provenance_unverified` | Caller supplied arrays but independence was not declared |
| `GUARANTEE_HEURISTIC` | `heuristic_area_scaled_no_finite_sample_guarantee` | Absolute residual × area scale; outside the strict construction |
| `GUARANTEE_EMPIRICAL` | `empirical_calibration_model_selection_exposed` | Artifact-derived normalised calibration whose split also selected the model |
| `GUARANTEE_UNVERIFIED` | `unverified` | Calibration sample size unknown |
| `GUARANTEE_UNAVAILABLE` | `unavailable` | Data missing/invalid/too small to form an interval |

`ConformalPredictor.guarantee_status()` evaluates in this fixed precedence:

1. `n is None` → `unverified`
2. `n < minimum_calibration_size(confidence)` → `unavailable`
3. threshold non-finite or ≤ 0 → `unavailable`
4. `use_normalized is False` → `heuristic_area_scaled_no_finite_sample_guarantee`
5. provenance `explicit` → `nominal_exchangeability_assumed` if `declare_independent_calibration`, else
   `empirical_calibration_provenance_unverified`
6. otherwise (artifact-backed, normalised) → `empirical_calibration_model_selection_exposed`

`minimum_calibration_size(0.90)` is 9, from `k = ⌈(n+1)(1−α)⌉ ≤ n`.

The served predictor is artifact-backed with `use_normalized=False` and `n = 450`, so it lands on step 4:
**`heuristic_area_scaled_no_finite_sample_guarantee`**. The same value is what `docs/AQUAMEDI_AI_MODEL_CARD.md`,
`docs/AQUAMEDI_AI_AI_ML_VALIDATION.md`, `docs/AQUAMEDI_AI_API_REFERENCE.md` and the frontend tests expect.

---

## 3. Model-selection exposure

| Constant | Wire value | Emitted when |
|---|---|---|
| `EXPOSURE_MODEL_SELECTION` | `val_split_used_for_model_selection` | Artifact-backed calibration |
| `EXPOSURE_NONE` | `none_declared` | Caller attested independence |
| `EXPOSURE_UNKNOWN` | `unknown` | Caller arrays without attestation; fallback defaults |

`EXPOSURE_NONE` is named *declared* deliberately: it records the caller's declaration, not a verified fact.

---

## 4. Caller attestation semantics

`ConformalPredictor(..., calibration_sample_size=n, declare_independent_calibration=...)` and
`GroupConformalPredictor.calibrate(..., declare_independent_calibration=False)` accept an assertion from the caller.

Guarantees enforced in code:

1. **The assertion is documented** as the caller's assertion (`calibrate` docstring, module docstring).
2. **It is never represented as verified.** The wire value is literally `nominal_exchangeability_assumed`, and the
   exposure value is `none_declared`.
3. **Assumed vs verified is distinguishable.** `nominal_exchangeability_assumed` + `none_declared` = assumption;
   `empirical_calibration_provenance_unverified` + `unknown` = unverified; artifact-backed + model-selection
   exposure = empirically calibrated. There is no wire value that means "independently verified", because the
   system has no way to verify it.
4. **No supplied array automatically qualifies.** Without the flag the result is
   `empirical_calibration_provenance_unverified`, never nominal.
5. **Artifact-backed calibration still discloses exposure** — `val_split_used_for_model_selection`.
6. **Frontend wording matches** — `empirical_calibration_provenance_unverified` is in `GUARANTEE_FREE_STATUSES`, so
   the UI appends the no-guarantee suffix.

The attestation flag is not reachable from any HTTP route: the only production route
(`POST /api/v1/predictions/conformal-interval`) uses the process-wide artifact-backed predictor. Attestation is a
research/library-level capability.

---

## 5. Interval construction and units

```
s(A)      = 0.8 + 0.2 · clamp(A, 0.5, 5.0)          # dimensionless, 0.9 – 1.8
threshold = q_norm if use_normalized else q_hat      # m³ (normalised path reconstructed × s(A))
lower     = max(0, ŷ − threshold·s(A))
upper     = ŷ + threshold·s(A)
```

`threshold_units` and `interval_construction` are emitted so a consumer cannot confuse the absolute (m³) and
area-normalised score families. They are not interchangeable:

* `m3_absolute_residual` — `q_hat_m3` = 45.68 (stored), served default;
* `m3_area_normalized_residual` — `q_norm_m3` = 25.661, research/group path.

The group-conditional predictor is calibrated on normalised scores and is deliberately **not** wired into the
production prediction path.

---

## 6. Missing data behaviour

When calibration is insufficient or the threshold is invalid the response returns
`status = INSUFFICIENT_CALIBRATION_DATA`, `coverage_type = "unavailable"`, `guarantee_status = "unavailable"`,
`calibration_source = null`, and `lower_bound_m3 = 0.0` with `upper_bound_m3 = interval_width_m3 = inf`. Pydantic
serializes the non-finite values as JSON `null`; the frontend treats `null`/non-finite as "unavailable" and never
renders a fabricated interval. No sample maximum is substituted for a quantile that cannot exist.

---

## 7. What is still not valid, and why it cannot be fixed here

| Gap | Consequence | Fix requires |
|---|---|---|
| Calibration split also selected the model | Exchangeability violated | Four-way split + retraining |
| Area multiplier applied at serving time | Outside strict construction | Retrain with area-aware normalisation, or drop the multiplier |
| Stored `q_hat = 45.68` transcription | Threshold not exactly the computed quantile | Artifact regeneration (currently conservative) |

All three are disclosed in the API metadata, the model card, the project report, the viva answers and the speaker
notes. None is claimed as a guarantee anywhere in the current tree.
