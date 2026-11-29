# Phase U8.5 — Comprehensive Final Remediation: Executive Summary

**Repository:** `purvansh1076/AquaMed-AI`
**Branch:** `fix/submission-audit-2026-11-22`
**Starting and final HEAD:** `54e743d2031c7b46f02a10ff8dcb93fa5992555f`
**Scope:** one coordinated local remediation — no further phase chain, no Git write operations,
no retraining, no artifact replacement.

---

## 1. What this phase did

U8.4 corrected the *code* and the *model card*. It deliberately left the narrative and academic
materials untouched and listed them as outstanding debt. U8.5 closes that debt and finishes the
remaining statistical-metadata work, so that the repository now says one consistent thing everywhere.

Five workstreams:

1. **Caller-supplied calibration provenance (behaviour change).** Supplying calibration arrays no
   longer automatically earns `nominal_exchangeability_assumed`. A supplied array is not evidence that
   the split is independent, so the default is now
   `empirical_calibration_provenance_unverified`. The nominal label is reachable only through an
   explicit caller attestation (`declare_independent_calibration=True`).
2. **Threshold and coverage reconciliation.** Every reported coverage figure was traced. The
   `408/451 = 90.47%` figure that appeared in the model card, project report, integrity report and
   seminar slides is **not reproducible**; it is replaced by the reproduced `407/451 = 90.24%`
   (unscaled) and `439/451 = 97.34%` (area-scaled, served).
3. **Dataset-count reconciliation.** Every current document now states `3,000 = 2,099 + 450 + 451`,
   matching `evaluation_results.json`. The `3,601 / 2,700` description is identified as a description
   of a 3,600-record run that exists in no artifact.
4. **Model-identity correction.** The model card described a 10-feature model with
   `n_estimators=100`, `max_depth=5`, `learning_rate=0.10`. The shipped artifact was read directly and
   has **22 features, 300 / 6 / 0.05**, with `best_iteration = 120`. The card now matches the artifact.
5. **Academic materials.** Fifteen submission-facing documents and the seminar slide generator were
   corrected to explain the implementation honestly, without weakening the engineering achievements.

## 2. Evidence added in this phase

Read directly from `backend/data/models/xgb_model.joblib` (read-only, no write):

| Fact | Value |
|:--|:--|
| `n_features_in_` | **22** |
| `n_estimators` | 300 |
| `max_depth` | 6 |
| `learning_rate` | 0.05 |
| `subsample` / `colsample_bytree` | 0.80 / 0.80 |
| `reg_alpha` / `reg_lambda` | 0.1 / 1.0 |
| `best_iteration` (from early stopping) | **120** |
| `best_score` | **29.57775911840757** |

`best_score` equals the XGBoost validation RMSE recorded in `evaluation_results.json`
(`29.57775935909683`) to 1e-6, which independently confirms that the 450-record validation split was
the early-stopping set and that it produced the residuals used for calibration.

## 3. Verification

| Check | Command | Result | Exit |
|:--|:--|:--|:--:|
| Backend suite | `pytest -q` | **1008 passed**, 5 warnings, 56.78 s | 0 |
| Frontend suite | `npx vitest run` | **118 passed** / 13 files, 71.50 s | 0 |
| TypeScript | `npx tsc -b` | clean | 0 |
| Production build | `npm run build` | built in 998 ms | 0 |
| Lint | `npx oxlint` | 0 errors, 14 warnings (unchanged) | 0 |

Test deltas against the U8.4 baseline: backend 990 → **1008** (+18), frontend 117 → **118** (+1).
No existing test was deleted, skipped or weakened.

Protected artifacts were verified byte-identical before and after:

```
a4285bc8…a4d  evaluation_results.json
0b320f07…d56  xgb_model.joblib
84d37e0d…d75  rf_model.joblib
bdaa3f8e…2dd  encoders.joblib
```

`git status --porcelain -- backend/data` is empty; HEAD is unchanged.

## 4. Final classification

| # | Finding | Classification |
|:--:|:--|:--|
| 1 | Caller-supplied arrays no longer auto-qualify as nominal | **Fixed and tested** |
| 2 | New `empirical_calibration_provenance_unverified` status wired through backend, frontend and types | **Fixed and tested** |
| 3 | Group-conformal path now requires declared independence and emits selection exposure | **Fixed and tested** |
| 4 | Guarantee vocabulary removed from 15 submission documents and the slide generator | **Fixed and tested** |
| 5 | Dataset counts corrected to `3,000 / 2,099 / 450 / 451` | **Fixed and tested** |
| 6 | Model card hyperparameters and feature set corrected to the shipped artifact | **Fixed and tested** |
| 7 | `45.68` is a transcription error of `44.68` | **Empirically supported** |
| 8 | Both stored thresholds are XGBoost-derived | **Empirically supported** |
| 9 | `best_model = RandomForest` is correct under the trainer's own rule | **Empirically supported** |
| 10 | `90.47% (408/451)` coverage | **Unresolved historical figure** — not reproducible; replaced by measured values |
| 11 | `45.6798` threshold quoted in narrative documents | **Unresolved** — no variant reproduces it |
| 12 | Origin of the `3,601` record count | **Unresolved** — matches no artifact, log or manifest |
| 13 | Historical digest `85C1972F…` | **Unresolved** — not reproducible from any revision |
| 14 | Selection-contaminated calibration | **Requires retraining** (four-partition redesign) |
| 15 | Area scaling outside the strict conformal construction | **Requires retraining / redesign** |
| 16 | Regenerating `evaluation_results.json` with the corrected threshold | **Outside current authorization** |
| 17 | Validation on independent regional data | **Requires future data collection** |

## 5. The five criteria, kept separate

These are answered in full in `FINAL_SUBMISSION_READINESS.md`. In short:

1. **Software-tested — yes.** 1008 backend and 118 frontend tests pass; build and typecheck are clean.
2. **Statistically honest — yes.** The code, the API response, the frontend note and every current
   submission document now state the same thing: empirical calibration, no formal guarantee.
3. **Academically submission-ready — yes, for a viva on this work.** The materials explain what was
   built, what was measured, and precisely which statistical claim is *not* being made.
4. **Scientifically validated on independent regional data — no.** All records are synthetic
   FAO-56 simulations. No field telemetry, no IMD/CWC calibration.
5. **Ready for a supervised field pilot — not yet.** A pilot needs a disjoint calibration split, real
   regional ground truth, and an approved data-collection protocol.

## 6. Explicit non-claims

This phase does **not** establish, and the project must not be described as having:

- a distribution-free finite-sample coverage guarantee;
- a certified 90% coverage probability for any individual prediction;
- group-conditional coverage on the served path;
- a repaired or independent calibration split;
- validation against real field data.

What it does establish: one internally consistent working tree in which the software, the API, the
UI and the academic documents all describe the same, defensible statistical position.
