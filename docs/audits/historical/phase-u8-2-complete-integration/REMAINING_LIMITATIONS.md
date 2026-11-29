# AquaMedi AI — Remaining Limitations (U8.2)

**Document ID:** `REMAINING_LIMITATIONS.md`
**Date:** November 28, 2026

Everything below is unresolved by design, blocked by constraints, or outside the
authorized scope. Nothing here is claimed as fixed.

---

## 1. Statistical Limitations

### L1 — The served threshold does not match the exact order statistic (open)
`evaluation_results.json` records `q_hat_m3 = 45.68`, but recomputation on the seeded
calibration split gives `s_(406) = 44.584 m³` (XGBoost) / `44.484 m³` (RandomForest).
The artifact is ~2.5% conservative. **Cannot be corrected** without writing to a model
artifact, which this phase forbade. Pinned by a regression test; documented in
`CONFORMAL_STATISTICAL_VALIDATION.md` §3.1.

### L2 — The served interval is not a strict split-conformal interval (open)
`ŷ ± q_hat · s(A)` multiplies an absolute-residual quantile by a point-dependent factor,
so the finite-sample guarantee does not formally transfer. Measured coverage on the
held-out split is **97.34%** — conservative in direction, but an empirical observation on
one synthetic split, not a guarantee. Labelled
`heuristic_area_scaled_no_finite_sample_guarantee` at runtime and in the UI.
A strictly valid served interval would require adopting the normalized construction,
which would change every production interval width by ~44%.

### L3 — Calibration count is inferred, not recorded (open)
The artifact has no `n_cal` field. The 450 figure is read from `dataset.n_val`, which is
strong but indirect: it proves the partition size, not that the exact 406th order
statistic produced 45.68 (see L1). When that field is absent, the size is reported as
`null` and the guarantee as `unverified` — never as 450.

### L4 — `min_group_size` is a heuristic (by design)
No group-conditional coverage guarantee is asserted anywhere. `group_conditional_guarantee`
now means only "calibrated on the group's own scores", with the within-group
exchangeability and representativeness requirements stated in the interpretation text.

### L5 — Group predictor is not in the production path (by design, Option B)
`group_conformal_predictor` has no production importer. Group-specific intervals are
available for research and validation only. Wiring them in requires an explicit decision
about the normalized-vs-physical basis (see `CALIBRATION_PROVENANCE_AND_UNITS.md` §2.3).

### L6 — Single synthetic split, no repeated-CV conformal validation (open)
Coverage figures come from one seeded 70/15/15 split of synthetic FAO-56-derived data.
`phase_e_repeated_cv.json` exists but was not re-run, and no conformal coverage study was
executed across folds. No claim of regional or field validity is made.

---

## 2. Documentation Inconsistencies Left Standing

| Item | Detail |
| :--- | :--- |
| Dataset size | `AQUAMEDI_AI_MODEL_CARD.md` §5 states N = 3,601 with a 2,700 training partition; `evaluation_results.json` states N = 3,000 with 2,099 train. Both agree on 450 calibration / 451 test. |
| Order statistic typo | `AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md` writes "44.68 m³ ≈ 45.68 m³", which likely records the true value next to the deployed constant. |
| U7.5 / U8.1 test counts | 872 backend / 95–97 frontend do not match the actual 968 / 115. |
| U8.1 §10 artifact manifest | Lists `candidate_v3_xgboost.json`, `candidate_v3_feature_metadata.json`, `performance_comparison.json`, `pipeline_summary.json`, root `feature_importance.json` — **none of these files exist**. |

These were **not** edited: the mandate preserved historical audit documents rather than
rewriting them. They are flagged here instead. The six U7.3 dossiers were restored from
`a76f410` into `docs/archive/audits/phase-u7-3-conformal-remediation/` where they were
absent.

---

## 3. Verification Gaps in This Phase

* The full backend suite was **not** run before modification (the prior step was
  read-only), so 968 is a post-change measurement, not a verified delta.
* No browser, visual or end-to-end verification of the frontend. The new component is
  covered by 18 unit tests, `tsc`, and a successful production build only.
* No load, latency or memory measurement of the added provenance lookup. It is cached per
  process, so steady-state cost is zero, but this was not benchmarked.
* No Workers/edge or container deployment validation.
* Coverage reporting (`npm run test:coverage`) was not generated.

---

## 4. Explicit Non-Claims

* **U7.5 did not audit this integrated Branch B implementation.** Its verdict applies to
  Branch A's commit `a76f410`, before harmonization.
* No scientific, agronomic, regional or field validation is claimed. All data is synthetic.
* No production-readiness claim. Passing tests do not establish statistical validity.
* No claim that the deployed 90% target is achieved for any individual prediction.

---

## 5. Out-of-Scope Items Deliberately Not Done

* Retraining models to obtain a certified calibration count.
* Rewriting `evaluation_results.json` to add `n_cal`, recalibrate, or add units.
* Wiring the group predictor into `predictor.py` / `scenario_service.py`.
* Changing the served `use_normalized=False` default.
* Introducing a `group` parameter on the public conformal route.
* Any Git state change: staging, commit, branch, push, PR, merge, deploy.
