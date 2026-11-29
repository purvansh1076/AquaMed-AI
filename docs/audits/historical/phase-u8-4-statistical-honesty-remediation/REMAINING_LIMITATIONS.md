# Remaining Limitations

Everything below is **not** fixed by Phase U8.4. It is separated into what is structurally true of the
system, what is outstanding documentation debt, and what would need authorization.

---

## 1. Statistical limitations (structural — cannot be fixed by editing code)

| # | Limitation | Consequence |
|:--|:--|:--|
| L1 | **Selection-contaminated calibration.** `n_val` performed XGBoost early stopping and then produced the residual quantile. | No formal conformal validity; `guarantee_status` therefore never claims one. Fixing requires the four-partition redesign and retraining. |
| L2 | **Area scaling is outside split conformal.** The served interval multiplies an absolute-residual quantile by `s(A) = 0.8 + 0.2·clip(A,0.5,5.0)`. | The 90% level is a target, not a bound. Reported status: `heuristic_area_scaled_no_finite_sample_guarantee`. |
| L3 | **Recorded threshold is a digit error.** `q_hat_m3 = 45.68` is `44.68` mis-recorded (proven via the exact `q_norm` match). | Deliberately retained (conservative: 90.24% vs 90.02% unscaled). Correcting it narrows the interval; must come from an authorized regeneration, not a hand edit. |
| L4 | **Over-coverage is unexplained.** Served coverage is 97.34% at a 90% target. | Could be conservatism in the threshold, area scaling, or selection contamination. The artifacts cannot separate these, so no causal claim is made. |
| L5 | **No per-record guarantee.** Coverage is marginal, not conditional. `group_conditional_guarantee` is `False` on every served path. | A single farmer's interval may not cover with 90% probability. |
| L6 | **Group component is uncalibrated in production.** `group_conformal_predictor` is never `calibrate()`d at runtime; it serves artifact `q_norm` and reports `unverified`. | It remains a research/validation component with no production importer. |
| L7 | **No run linkage.** The artifact records no training-run id, timestamp, or model hash for the conformal block. | Threshold↔model pairing is *numerically* proven, not *documentarily* proven. |

## 2. Threshold provenance still unresolved

| Item | Status |
|:--|:--|
| The `45.6798` figure quoted in several narrative documents | **unresolved** — no variant reproduces it (closest 45.5316) |
| The moment `44.68 → 45.68` was typed | unobserved; commit `8e7cf9c` hand-appended the block, and no script writes those keys |
| Whether the author's source value was the interpolated `44.676646` or the exact `44.583988` | `q_norm` supports the interpolated value; the authoring run is not recoverable |
| Historical digest `85C1972F…` | **unresolved** — not reproducible from any revision (see `ARTIFACT_HASH_HISTORY.md`) |

## 3. Documentation debt not addressed in this phase

These documents still assert a "distribution-free finite-sample guarantee" and/or the 3,601-record
dataset. They were **not** rewritten, because they are narrative, seminar or historical audit artifacts,
and rewriting them would obscure what the project actually claimed at the time.

| Document | Stale claim |
|:--|:--|
| `docs/AQUAMEDI_AI_PROJECT_REPORT.md` | "distribution-free 90% confidence intervals", 45.6798 |
| `docs/AQUAMEDI_AI_SEMINAR_SPEAKER_NOTES.md` | "provable confidence intervals", "guaranteed to fall within", 3,601 / 2,700 |
| `docs/AQUAMEDI_AI_VIVA_QUESTIONS.md` | "Exact Finite-Sample Coverage", 3,601 / 2,700 |
| `docs/AQUAMEDI_AI_FINAL_ML_MODEL_INTEGRITY_REPORT.md` | "PASSED (Distribution-free validity maintained)", N=3601 |
| `docs/AQUAMEDI_AI_FINAL_ML_CONSISTENCY_AUDIT.md` | "guarantee 90% finite-sample coverage" |
| `docs/AQUAMEDI_AI_MODEL_CARD.md` §1/§3/§4 | still describes a 10-feature model with `n_estimators=100`, `max_depth=5`, `learning_rate=0.10`; the shipped artifact has 22 features, 300 / 6 / 0.05 |
| `docs/RELEASE_NOTES.md`, `docs/PR_DESCRIPTION.md` | "distribution-free uncertainty estimation" |
| `docs/AQUAMEDI_AI_MASTER_ARCHITECTURE.md`, `docs/AQUAMEDI_AI_SYSTEM_ARCHITECTURE.md`, `docs/AQUAMEDI_AI_API_REFERENCE.md` | "finite-sample distribution-free", `q_hat_base: 45.68` |
| `scripts/generate_seminar_presentation.py` | generated slides assert the guarantee and 3,601 records |
| `docs/audits/phase-u8-2-complete-integration/CALIBRATION_PROVENANCE_AND_UNITS.md` §1.1 | "val is never fitted on" — superseded by `CALIBRATION_VALIDITY_CORRECTION.md`; left intact as the historical record |
| `docs/audits/phase-u8-3-independent-audit/*` | "560ab24 blob" attribution superseded by §3 of `ARTIFACT_HASH_HISTORY.md` |

## 4. Engineering debt observed but out of scope

| Item | Note |
|:--|:--|
| `evaluation_results.json` is CRLF in the worktree, LF in git | causes recurring hash confusion; a `.gitattributes` policy would fix it (not applied — repository-wide config change) |
| No `conformal` writer script exists | the block was hand-edited, which is how the digit error entered; the training pipeline should emit it |
| `best_model` is computed but unused by serving | either serve `best_model` or document the override in the artifact itself |
| `docs/AQUAMEDI_AI_MODEL_CARD.md` §1/§3/§4 describe a previous model revision | needs a full revision pass, not a one-line fix |
| `candidate_v3_xgboost.json` does not exist although earlier mandates named it | unrelated to U8.4; still absent |
| Frontend `dist/` build emits an `INEFFECTIVE_DYNAMIC_IMPORT` advisory | pre-existing, does not fail the build |

## 5. Requires explicit authorization

| Work | Why it needs approval |
|:--|:--|
| Four-partition retraining (train / model-selection / calibration / test) | changes the fitted model |
| Regenerating `evaluation_results.json` with `q_hat_m3 = 44.676646` (or the exact `44.583988`) | replaces a model artifact |
| Any change to `xgb_model.joblib`, `rf_model.joblib`, `encoders.joblib` | replaces a model artifact |
| Switching the served model to `best_model = RandomForest` | changes production predictions |
| Rewriting the narrative/seminar documents in §3 | broad editorial change beyond this phase's mandate |

## 6. Explicit non-claims

This phase does **not** establish, and the system must not be described as having:

- a distribution-free finite-sample coverage guarantee;
- a certified 90% coverage probability for any individual prediction;
- group-conditional coverage;
- a repaired calibration set.

What it does establish: the code, API and model card now describe the deployed procedure accurately, and
tests prevent the contradictory claim from returning.
