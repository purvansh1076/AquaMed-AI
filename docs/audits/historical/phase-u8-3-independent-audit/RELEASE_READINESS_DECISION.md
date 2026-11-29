# AquaMedi AI — Release Readiness Decision (U8.3)

**Document ID:** `RELEASE_READINESS_DECISION.md`
**Date:** November 29, 2026

---

## 1. Decision

```text
================================================================================
FINAL PHASE U8.3 VERDICT:

   U8.3C — MATERIAL DEFECTS FOUND; REMEDIATION REQUIRED
================================================================================
```

**Not U8.3A** — despite a fully green regression suite, two claims carried by the shipped
API are not true: the calibration set was used for early stopping, and the `method` field
promises a finite-sample guarantee the served construction does not deliver.

**Not U8.3B** — "documented statistical limitations" would require the early-stopping
contamination to be documented. It is not mentioned in any U8.2 document; the U8.2 report
states the opposite ("val is never fitted on").

**Not U8.3D** — nothing is inconclusive. Every number reproduced; every hash resolved.

---

## 2. Acceptance Criteria Assessment

| # | Criterion | Status |
| ---: | :--- | :--- |
| 1 | Branch B artifact-derived threshold loading preserved | ✅ |
| 2 | Threshold units mathematically consistent | ✅ (verified by dimensional analysis + single-application test) |
| 3 | Calibration sample count evidence-based or explicitly unknown | ✅ (450 from `dataset.n_val`; `unverified` when absent) |
| 4 | `k > n` handled correctly | ✅ (refusal, no clamping, tested) |
| 5 | Group calibration does not falsely claim conditional guarantees | ✅ (wording corrected; isolated) |
| 6 | API responses are valid JSON | ✅ (raw-byte verified, no `Infinity`/`NaN`) |
| 7 | Frontend handles unavailable intervals correctly | ✅ (18 tests, typed) |
| 8 | Auth/authz intact | ✅ (401 anon, 200 expert/guest, 422 validation) |
| 9 | Backend tests pass | ✅ 968 |
| 10 | Frontend tests pass | ✅ 115 |
| 11 | Build and typecheck succeed | ✅ |
| 12 | Artifact hashes unchanged | ✅ 43/43 |
| 13 | **Documentation matches the actual implementation** | ❌ **F1, F2, F3** |
| 14 | No unrelated functionality broken | ✅ |

Criterion 13 fails. Criteria 1–12 and 14 pass.

---

## 3. Findings and Required Remediation

| ID | Severity | Finding | Remediation |
| :--- | :--- | :--- | :--- |
| **F2** | **High (fix before PR)** | Live response asserts `method = "…(Distribution-Free Finite-Sample Guarantee)"` alongside `guarantee_status = heuristic_area_scaled_no_finite_sample_guarantee` | Change `METHOD_NAME` (and `group_conformal.GLOBAL_METHOD`) to describe the actual construction, e.g. "Split Conformal Prediction (Area-Scaled Absolute Residual)"; let `guarantee_status` carry the statistical claim. Update the two tests/docs that quote the string. One-line change per constant. |
| **F1** | **High (document before PR)** | XGBoost was early-stopped on the validation split (`best_iteration = 120`), so the 450-record calibration set is selection-contaminated; the guarantee premise fails for the served model | Correct the code docstring ("which the training pipeline never fits on") and `CALIBRATION_PROVENANCE_AND_UNITS.md` §1.1; add this to the limitations list; stop labelling any model trained with early stopping as `nominal_exchangeability_assumed` on this calibration set. A true fix needs a dedicated calibration split — i.e. retraining — which is **out of scope and requires explicit authorization**. |
| **F3** | Medium | `q_hat_m3 = 45.68` is a mis-recording of `44.676646`; `q_norm_m3 = 25.661` reproduces exactly, proving the procedure | Document the digit-error diagnosis (not merely "conservative") in the U8.2 limitations; keep the deployed value (conservative) until an authorized artifact regeneration. |
| **F4** | Medium | Served model = XGBoost while artifact `best_model = RandomForest`; RF at the served threshold gives 89.80% coverage | Document the pairing explicitly; state that the threshold is XGBoost-calibrated and must not be reused for RF. |
| **F5** | Low | Dead code: unused `_load_q_hat_from_artifacts`, unused `GroupConformalPredictor._base`, unused `import math`; `calibration_source: "global"` on an unavailable interval | Remove or wire the helpers; delete the unused attribute/import; set `calibration_source: null` when `coverage_type == "unavailable"`. |
| **F6** | Low | Nine historical audits certify `85C1972F…` as the artifact hash; the file changed at `8e7cf9c`, invalidating all of them | Add a one-line note to the archived reports' index or the U8.3 record (this audit) rather than editing historical documents; adopt the hash-auditing convention in `ARTIFACT_INTEGRITY_AUDIT.md` §4. |
| **F7** | Info | `DEFAULT_Q_HAT_M3` comment claims "90.24% empirical coverage" — reproduced, so accurate; but a stale `.pyc` and an unreconciled model-card dataset size (3,601 records vs artifact 3,000) persist | Regenerate `.pyc` implicitly; flag the model-card discrepancy in the limitations list. |

---

## 4. What Is Ready

Independently verified and mergeable as-is:

* Exact finite-sample order-statistic implementation, `k > n` refusal, non-finite filtering.
* Artifact-derived threshold with validated provenance, honest `unverified` degradation.
* Unit separation: physical serving path never consumes the normalized threshold.
* API serialization: 200 + `null` bounds, strict RFC 8259, no `Infinity`/`NaN`.
* Backward compatibility: no key removed or retyped.
* Frontend: nullable bounds, four distinct states, honest wording, 18 real tests, typed unions.
* Security: auth/RBAC/validation unchanged and re-verified.
* Regression: 968 backend / 115 frontend / tsc / build / lint all green.
* Artifact integrity: 43/43 unchanged.

## 5. What Is Not Ready

* The statistical guarantee claim for the served interval (F2, F1).
* The provenance narrative (F1, F3) and the model-card dataset size (F7).
* Release/PR approval, until F1 and F2 are addressed.

---

## 6. Recommended Sequence

1. **F2** — correct the `method` constants (smallest change, highest claim risk).
2. **F1** — correct the provenance documentation and the limitation list.
3. **F3/F4** — document the threshold error and the model/threshold pairing.
4. **F5** — remove dead code.
5. Re-run the suites (968 / 115 / build / lint) — expected unchanged.
6. Then request PR review with the corrected claim set.

Items requiring separate authorization (not in this phase): retraining with a dedicated
calibration split, regenerating `evaluation_results.json` with `q_hat_m3 = 44.676646` and a
recorded `n_cal` / `units` field, and re-freezing the historical artifact hash baseline.

---

## 7. Closing Statement

The conformal **engineering** in this worktree is correct, well-tested, and materially better
than the state it replaced: exact order statistics, honest unavailability, unit transparency,
artifact-derived provenance, and a frontend that no longer shows a fake interval.

The **claims** attached to it are not yet accurate. That is the difference between U8.3A and
U8.3C, and it is why this audit does not certify release readiness.
