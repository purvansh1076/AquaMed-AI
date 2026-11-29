# Remaining Limitations and Future Work

Everything below is **not** fixed by Phase U8.5. It is grouped by why it is still open: structural
truth about the system, missing history, or work that needs authorization.

---

## 1. Statistical limitations (structural)

| # | Limitation | Consequence | To fix |
|:--|:--|:--|:--|
| L1 | **Selection-contaminated calibration.** `n_val` drove XGBoost early stopping (`best_iteration = 120`) and then produced the residual quantile. | No formal conformal validity; the code never claims one. | Four-partition redesign + retraining. |
| L2 | **Area scaling sits outside split conformal.** The served margin multiplies an absolute-residual quantile by `s(A)`. | The 90% level is a target, not a bound. | Calibrate the normalised score `\|y−ŷ\|/s(A)` instead, or drop `s(A)`; requires regenerating thresholds. |
| L3 | **Recorded threshold is a digit error.** `q_hat_m3 = 45.68` is `44.68` mis-recorded. | Currently conservative (90.24% vs 90.02% unscaled). | Authorized regeneration with `44.676646` (narrows every interval). |
| L4 | **Over-coverage is unexplained.** Served coverage is 97.34% at a 90% target. | Cannot attribute the excess between threshold conservatism, area scaling, and selection contamination. | Controlled ablation on a fresh calibration split. |
| L5 | **No per-record guarantee.** Coverage is marginal; `group_conditional_guarantee` is `false` on all served paths. | One farmer's interval may not cover with 90% probability. | Requires conditional conformal methods plus sufficient per-group samples. |
| L6 | **Group component uncalibrated in production.** `group_conformal_predictor` is never `calibrate()`d at runtime. | Research/validation component with no production importer. | Wire in deliberately, with a real per-group calibration split. |
| L7 | **No run linkage in the artifact.** The `conformal` block has no run id, timestamp, model hash or residual digest. | Pairing is numerically proven, not documentarily proven. | Training pipeline must emit the block. |

## 2. Unresolved due to missing historical evidence

| Item | Status |
|:--|:--|
| `45.6798` quoted in narrative documents | **unresolved** — no variant reproduces it; closest is 45.5316 (`method="higher"`) |
| `408/451 = 90.47%` coverage | **unresolved** — reproduced values are 407/451 (90.24%) and 439/451 (97.34%) |
| The moment `44.68 → 45.68` was typed | **unobserved** — commit `8e7cf9c` hand-appended the block; no script writes those keys |
| Which value the author intended (44.676646 or 44.583988) | `q_norm` supports the interpolated value; the authoring run is not recoverable |
| Origin of the `3,601 / 2,700` counts | **unresolved** — matches no artifact, log or manifest |
| Historical digest `85C1972F…` | **unresolved** — not reproducible from any revision; U8.3's "560ab24 blob" is a commit id |

These are recorded, not guessed at. None of them blocks the software or the viva.

## 3. Engineering debt

| Item | Note |
|:--|:--|
| `evaluation_results.json` is CRLF in the worktree, LF in git | causes recurring hash confusion (three hash domains). A `.gitattributes` policy would fix it; that is a repository-wide config change, not applied. |
| No `conformal` writer script | the block is hand-maintained, which is how the digit error entered |
| `best_model` not used by serving | documented, not fixed — changing the served model is out of authorization |
| `candidate_v3_xgboost.json` absent | named in earlier mandates; unrelated to conformal; still absent |
| `INEFFECTIVE_DYNAMIC_IMPORT` build advisory | pre-existing; does not fail the build |
| `AQUAMEDI_AI_TECHNICAL_SEMINAR.pptx` is stale | the generator is corrected; the checked-in binary deck must be regenerated and visually reviewed |

## 4. Requires explicit authorization (not performed)

| Work | Why it needs approval |
|:--|:--|
| Four-partition retraining (train / model-selection / calibration / test) | changes the fitted model |
| Regenerating `evaluation_results.json` with `q_hat_m3 = 44.676646` | replaces a model artifact |
| Any change to `xgb_model.joblib`, `rf_model.joblib` or `encoders.joblib` | replaces a model artifact |
| Switching the served model to `best_model = RandomForest` | changes production predictions |
| Commit / push / PR / tag / release / deploy | Git and release operations |

## 5. Future work, in dependency order

**Step 1 — make the artifact self-describing (small, low risk).**
Have the training pipeline emit the `conformal` block with `alpha`, `n_cal`, `k`, `quantile_method`,
`residual_sha256`, `model_sha256` and `run_id`. This alone would have prevented every provenance
question in U8.3–U8.5.

**Step 2 — normalise the hash domains.**
Add a `.gitattributes` rule for `*.json` so the worktree, the blob and CI agree on one representation.

**Step 3 — four-partition retraining (needs authorization).**

| Partition | Share (indicative) | Permitted use |
|:--|--:|:--|
| train | ~65% | gradient fitting |
| model-selection | ~12% | early stopping / hyper-parameters |
| calibration | ~11% | residual quantile only |
| final test | ~12% | coverage measurement only |

Calibrate the **normalised** score so `s(A)` is inside the construction rather than applied afterwards.
Regenerate both thresholds and re-measure coverage. Only then does
`nominal_exchangeability_assumed` become defensible for the served artifact.

**Step 4 — independent regional validation (needs data collection).**
Collect field records for Ahmednagar/Godavari parcels and calibrate ET₀ against IMD/CWC station
archives. Until this happens the system remains a synthetic-benchmark demonstration.

**Step 5 — supervised field pilot.**
Only after Steps 1–4, with human-in-the-loop approval and the safety boundaries already documented in
`docs/KNOWN_LIMITATIONS.md` and `docs/phase-g/`.

## 6. Explicit non-claims

This phase does **not** establish, and the project must not be described as having:

- a distribution-free finite-sample coverage guarantee;
- a certified 90% coverage probability for any individual prediction;
- group-conditional coverage on the served path;
- a repaired or independent calibration split;
- validation against real field data;
- a corrected `q_hat_m3` artifact.

What it does establish: the code, API, UI and academic documents describe the deployed procedure
accurately and consistently, and tests prevent the contradictory claim from returning.
