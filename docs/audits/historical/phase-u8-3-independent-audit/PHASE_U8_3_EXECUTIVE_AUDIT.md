# AquaMedi AI — Phase U8.3 Executive Audit

**Document ID:** `PHASE_U8_3_EXECUTIVE_AUDIT.md`
**Phase:** U8.3 — Independent Integration, Statistical Correctness & Release Readiness Audit
**Repository:** `aquamedi-ai`
**Branch:** `fix/submission-audit-2026-11-22` @ `54e743d2031c7b46f02a10ff8dcb93fa5992555f`
**Date:** November 29, 2026
**Mode:** READ-ONLY. No source, test, dependency or Git state was modified.

---

## 1. Final Verdict

```text
================================================================================
FINAL PHASE U8.3 VERDICT:

   U8.3C — MATERIAL DEFECTS FOUND; REMEDIATION REQUIRED
================================================================================
```

**No functional regression exists.** All 968 backend tests, 115 frontend tests, the
TypeScript build, the Vite production build and lint pass on independent execution.
The defects are in **claim accuracy and metadata consistency**, not in runtime behaviour.

---

## 2. What Independently Reproduced

| U8.2 claim | Independently reproduced? | Evidence |
| :--- | :--- | :--- |
| 968 backend tests pass | **YES** — 968 passed, 56.06 s | §8 |
| 115 frontend tests pass | **YES** — 115 passed, 13 files, 51.92 s | §8 |
| TypeScript clean, build succeeds | **YES** — exit 0, built in 796 ms | §8 |
| Lint 0 errors | **YES** — 0 errors, 14 warnings | §8 |
| Served interval coverage 97.34% | **YES** — 97.34% | §5 |
| Normalized coverage 90.24% | **YES** — 90.24% | §5 |
| Exact 406th order statistic 44.584 m³ | **YES** — 44.583988 | §4 |
| 43/43 artifact hashes unchanged by U8.2 | **YES** | §9 |
| API returns strict JSON, null bounds | **YES** — verified on raw bytes | §7 |
| Group predictor isolated from production | **YES** — no importer | §6 |

Every quantitative claim in the U8.2 reports that I retested held.

---

## 3. Material Findings

### F1 — The calibration partition was used for XGBoost early stopping (HIGH)

`backend/app/ml/trainer.py` trains the served model with
`model.fit(X_train, y_train, eval_set=[(X_val, y_val)])` and
`"early_stopping_rounds": 20`; the persisted model reports **`best_iteration = 120`**.
The validation split therefore **selected the model**, so validation residuals are not
exchangeable with a future test point conditional on the fitted model. The split-conformal
finite-sample guarantee does not formally apply to the deployed XGBoost predictor.

`backend/app/ml/conformal_predictor.py` states the calibration partition is
"the held-out *validation* split … which the training pipeline never fits on", and
`CALIBRATION_PROVENANCE_AND_UNITS.md` §1.1 records "Fits on **train only**; `val` is
never fitted on". Both are true about **gradient fitting** and misleading about
**calibration validity**. The U8.2 limitations list does not mention this at all.

*Mitigating measurement:* val and test residual distributions are statistically
indistinguishable — val mean 18.817 / p90 44.384 vs test mean 18.631 / p90 44.526 —
and val residuals are **not** smaller than test residuals. So the selection effect is
structurally real but empirically undetectable on this split (see §4).

### F2 — Contradictory guarantee metadata on every response (HIGH)

The live endpoint returns, in the same JSON object:

```
"method":         "Split Conformal Prediction (Distribution-Free Finite-Sample Guarantee)"
"guarantee_status": "heuristic_area_scaled_no_finite_sample_guarantee"
"interpretation":   "… area scaling sits outside the strict split-conformal guarantee …"
```

A consumer reading `method` is told a finite-sample guarantee is delivered. The
`method` string is inherited (identical at `HEAD` and at `a76f410`), but U8.2 introduced
`guarantee_status` to correct exactly this overclaim and left the contradicting field in
place. This is the one finding that is unambiguously a code defect rather than a
documentation gap.

### F3 — `q_hat_m3 = 45.68` is a transcription error, not merely "conservative" (MEDIUM)

Artifact values, recomputed with one procedure (`np.quantile` at level `k/n` on the
validation split):

| Artifact field | Recorded | Recomputed | Match |
| :--- | ---: | ---: | :--- |
| `q_norm_m3` | 25.661 | **25.661027** | **exact to 4 dp** |
| `q_hat_m3` | 45.68 | **44.676646** (interp) / 44.583988 (exact) | off by **+1.00** |

Because `q_norm` reproduces exactly under the same procedure, the physical threshold was
computed the same way and then mis-recorded: **44.68 → 45.68**. The historical
`AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md` even writes
"44.68 m³ ≈ 45.68 m³", preserving the true value beside the deployed one.

U8.2 reported this as "conservative, not exact, two explanations possible". The evidence
above is stronger and was available: it is a single-digit error. U8.2 under-diagnosed it
(benign direction, but the report should say so).

### F4 — Served model is XGBoost while the artifact's best model is RandomForest (MEDIUM)

`best_model = "RandomForest"` in the artifact, but every serving default is XGBoost
(`api_models.py` request defaults, `WaterDemandPredictor.from_artifacts(model_name="XGBoost")`,
`build_agent_from_artifacts(model_name="XGBoost")`). Pre-existing, not introduced by U8.2.
Consequence: the deployed calibration (`q_hat` from XGBoost) matches the deployed model,
which is consistent — but if RandomForest were served, the same threshold yields
**89.80%** test coverage, below the nominal 90%. The model/calibration pairing is
load-bearing and undocumented.

### F5 — Minor code hygiene (LOW)

* `_load_q_hat_from_artifacts()` is defined but referenced nowhere (dead code; kept as a
  "backward-compatible accessor" with no consumer).
* `GroupConformalPredictor._base` is constructed twice and never read (dead state).
* `import math` in `group_conformal.py` is unused after delegation to the shared helper.
* `calibration_source: "global"` is emitted for the *unavailable* interval, which reads
  oddly beside `coverage_type: "unavailable"` (cosmetic).
* Mixed CRLF/LF produces two different SHA-256 values for identical file content (see §9);
  a documentation hazard for any future integrity audit.

---

## 4. Statistical Position (independently derived)

* `n = 450`, `alpha = 0.10`, `k = ceil((451)(0.90)) = 406 <= 450` — the order statistic exists.
* Exact order statistic `s_(406) = 44.583988` (XGBoost) — **the code implements this correctly.**
* Served half-width `= q_hat · s(A)` with `s(A) = 0.8 + 0.2·clamp(A, 0.5, 5) ∈ [0.9, 1.8]`.
* Measured held-out coverage: 90.24% (served threshold, unscaled), 90.02% (exact order
  statistic), **97.34%** (served, area-scaled), 90.24% (normalized, area-scaled).
* Bounds are labelled `heuristic_area_scaled_no_finite_sample_guarantee` — **correct**.
* No finite-sample guarantee is claimed for the production interval; the normalized
  (`nominal_exchangeability_assumed`) path is research-only and not served.

The only guarantee claim that is unsupportable is `method`, and the `nominal_…` label
inside the isolated group predictor, both traced to F1/F2.

---

## 5. Documents in This Audit

| # | Document | Scope |
| ---: | :--- | :--- |
| 1 | `PHASE_U8_3_EXECUTIVE_AUDIT.md` | This file |
| 2 | `GIT_AND_CHANGE_INTEGRITY.md` | Branch, HEAD, worktree, scope |
| 3 | `CONFORMAL_STATISTICAL_AUDIT.md` | Math, reproduction, exchangeability |
| 4 | `CALIBRATION_PROVENANCE_AUDIT.md` | D1 trace, early stopping, typo proof |
| 5 | `UNIT_AND_AREA_SCALING_AUDIT.md` | Equations, units, double-scaling |
| 6 | `GROUP_CONFORMAL_AUDIT.md` | Order statistics, fallbacks, isolation |
| 7 | `API_AND_FRONTEND_AUDIT.md` | Live endpoint, raw JSON, React |
| 8 | `REGRESSION_RESULTS.md` | Exact commands and counts |
| 9 | `ARTIFACT_INTEGRITY_AUDIT.md` | Hash history resolution |
| 10 | `RELEASE_READINESS_DECISION.md` | Verdict, blockers, remediation |

---

## 6. What This Audit Does Not Claim

* No claim that U7.3 or U7.5 audited this integrated Branch B implementation.
* No claim of field, regional or agronomic validity; all data is synthetic (FAO-56 derived).
* No claim of production readiness.
* No browser/E2E testing was performed.
* No retraining, artifact regeneration, or calibration experiment was run; all numbers
  come from the committed models evaluated on the seeded, reproducible split.
