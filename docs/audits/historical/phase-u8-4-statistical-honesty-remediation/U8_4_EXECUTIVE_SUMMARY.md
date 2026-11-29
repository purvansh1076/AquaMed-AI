# Phase U8.4 — Executive Summary

**Task:** statistical-honesty and calibration-provenance remediation of the U8.3 findings.
**Branch:** `fix/submission-audit-2026-11-22` · **HEAD:** `54e743d2031c7b46f02a10ff8dcb93fa5992555f` (unchanged)
**Date:** 2026-11-28 · **Mode:** local only — no staging, commit, push, deploy, retraining or artifact replacement.

---

## 1. Outcome

| Verdict | Detail |
|:--|:--|
| **Code and claim remediation** | **COMPLETE** — contradictory guarantee metadata removed, provenance made explicit, dead code deleted, tests added |
| **Statistical guarantee** | **NOT acquired, and not claimed.** The served interval remains empirical |
| **Model/evaluation artifacts** | **byte-for-byte unchanged** (verified: `git status -- backend/data` is empty; see `ARTIFACT_HASH_HISTORY.md`) |
| **Regression status** | **green** — 990 backend / 117 frontend tests, 0 failures |

The system now says exactly what it does. It does not do more than it did.

## 2. Confirmed facts established in this phase

1. **F1 — the calibration split is selection-contaminated (confirmed in source).**
   `trainer.train_xgboost` calls `model.fit(X_train, y_train, eval_set=[(X_val, y_val)], ...)` with
   `early_stopping_rounds = 20` in `XGB_PARAMS`. The validation split therefore chooses the retained
   boosting iteration; the *same* 450 records then produce the conformal residual quantile. Gradient
   parameters are fitted on `train` only, but the model is selected on `val`. Exchangeability between
   that calibration set and future data is not established.

2. **F2 — the contradiction was real and is gone (verified on the wire).**
   Before: a response carried `method = "Split Conformal Prediction (Distribution-Free Finite-Sample
   Guarantee)"` together with `guarantee_status = "heuristic_area_scaled_no_finite_sample_guarantee"`.
   Now: `method = "Split Conformal Prediction (Empirical Calibration; Area-Scaled Interval)"`, and the
   statistical claim lives **only** in `guarantee_status`.

3. **F3 — `45.68` is a transcription error for `44.68` (reproduced).** The identical quantile procedure
   applied to the same XGBoost residuals yields `q_norm = 25.661027`, recorded as `25.661` — an exact
   match. Applied to absolute residuals it yields `44.676646`, which is `44.68` at two decimals. The
   stored `45.68` differs by exactly `+1.00` in the leading digit after `4`. Details in
   `THRESHOLD_RECONCILIATION.md`. The deployed value is deliberately **not** changed.

4. **F4 — the thresholds belong to XGBoost, and `best_model` is not stale (corrected finding).**
   `q_norm = 25.661` matches XGBoost (`25.661027`) and not RandomForest (`25.306126`), which proves both
   stored thresholds came from XGBoost residuals. `best_model = "RandomForest"` is *internally correct*
   under the trainer's rule (RF test MAE `17.486` ≤ XGB `18.631`); the discrepancy is that the serving
   layer defaults to XGBoost for size/latency. This refines the U8.3 framing, which called the field
   stale. See `MODEL_THRESHOLD_PROVENANCE.md`.

5. **F5 — dead code removed, not merely unused.** `_load_q_hat_from_artifacts`, `GroupConformalPredictor._base`
   and `import math` were confirmed unreferenced (no call sites, no dynamic access) and deleted. An
   unavailable interval no longer reports `calibration_source = "global"`.

6. **F6 — three digest domains, one measured difference.** The artifact is CRLF in the worktree
   (`a4285bc8…`) and LF in git (`53f21d99…`); its git blob id is a SHA-1 (`d2b5102a…`). The historical
   `85C1972F…` figure could **not** be reproduced from any current or parent revision and is recorded as
   unresolved, while the line-ending mechanism it was attributed to is confirmed and measured.

7. **F7 — the model card's dataset count was wrong.** Every shipped artifact records
   `n_total = 3000` (`2099 / 450 / 451`), reproduced exactly by the seeded generator. The card's
   `3,601 / 2,700 / 450 / 451` description matches no artifact; it is corrected to the artifact values
   and the `3,601` claim is marked unreconciled. See `DATASET_COUNT_RECONCILIATION.md`.

## 3. What changed

| Area | Change |
|:--|:--|
| `conformal_predictor.py` | docstring rewritten (early-stopping exposure, four-partition target); `METHOD_NAME` no longer claims a guarantee; new `GUARANTEE_EMPIRICAL` status; new `calibration_selection_exposure` provenance and response field; `calibration_source: null` when unavailable; dead loader deleted |
| `group_conformal.py` | guarantee wording removed from module/class docs and `GLOBAL_METHOD`; `_base` and `import math` deleted; empirical status for artifact-derived scores; `calibration_source: null` when unavailable |
| `agronomy_routes.py` | endpoint description no longer promises "mathematically guaranteed" bounds |
| `PredictionsPanel` (frontend) | heuristic/empirical intervals now state that no finite-sample guarantee is claimed |
| `types/api.ts` | new guarantee value and `ConformalSelectionExposure` type |
| `AQUAMEDI_AI_MODEL_CARD.md` | dataset counts corrected; guarantee section replaced by empirical status; limitations expanded |
| tests | new `test_statistical_honesty_u8_4.py` (22 tests) + 2 frontend wording tests |

## 4. What was deliberately not done

- No retraining, no re-calibration, no artifact regeneration. `q_hat_m3 = 45.68` stays as recorded.
- No formal coverage guarantee is claimed anywhere in code, API output, or the model card.
- `RandomForest` was not substituted for the served model, and the served model was not replaced by `best_model`.
- Historical audit reports (U8.1–U8.3) were not rewritten; `THRESHOLD_RECONCILIATION.md` records where
  U8.2's "never fitted on" phrasing and U8.3's "560ab24 blob" attribution are superseded.
- The many seminar/report documents that still describe a "distribution-free finite-sample guarantee"
  were enumerated but not rewritten; they are listed in `REMAINING_LIMITATIONS.md` as future work.

## 5. Bottom line

The interval is an **empirically calibrated, area-scaled, conservative heuristic** whose 90% level is a
target, not a theorem. Fixing that properly requires four disjoint partitions and a regenerated artifact
— work that needs explicit authorization and is out of scope here.
