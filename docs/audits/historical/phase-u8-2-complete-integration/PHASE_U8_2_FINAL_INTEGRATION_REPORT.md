# AquaMedi AI — Phase U8.2 Final Integration Report

**Document ID:** `PHASE_U8_2_FINAL_INTEGRATION_REPORT.md`
**Phase:** U8.2 — Complete Conformal Integration & Statistical Remediation
**Repository:** `aquamedi-ai`
**Branch:** `fix/submission-audit-2026-11-22` @ `54e743d2031c7b46f02a10ff8dcb93fa5992555f` (unchanged)
**Source branch:** `fix/conformal-small-sample-remediation` @ `a76f410017ac7c4b9b24b49fd56e6422abbe2a5d`
**Common base:** `f4d573d42929aca616c9f3f72b084f5e3514673d`
**Date:** November 28, 2026
**Verdict:** **U8.2B — COMPLETE WITH DOCUMENTED STATISTICAL LIMITATIONS**

---

## 1. Executive Summary

The previously uncommitted harmonization of Branch A's conformal remediation into
Branch B was preserved, completed, and regression-verified. Three substantive
defects were fixed, one statistical overclaim was removed, and the whole tree now
passes 968 backend tests, 115 frontend tests, a clean TypeScript build and a clean
lint run.

| Objective | Outcome |
| :--- | :--- |
| Reconcile CP-01 / CP-02 with Branch B | Done — preserved and extended |
| Trustworthy calibration metadata (D1) | Done — derived from `evaluation_results.json:dataset.n_val` (450) |
| Normalized vs physical units (D3) | Resolved by **Option B (safe isolation)** with validated conversion tests |
| Artifact-derived threshold loading | Preserved (`q_hat = 45.68 m³` from disk) |
| Insufficient-calibration behavior (CP-01) | Correct; reachable and tested end-to-end |
| Group fallback transparency (CP-02) | Preserved, hardened, no false conditional-guarantee claims |
| FastAPI serialization | Verified against the **real** endpoint and predictor |
| Frontend nullable intervals | Correct, typed, tested (18 new tests) |
| Model artifacts | **43/43 hashes identical** |
| Documentation | 9 U8.2 documents + 6 restored U7.3 dossiers |

---

## 2. What Was Found Before Implementation

The working tree already contained a correct byte-identical port of Branch A's
`group_conformal.py` and its 13-test remediation suite, a manual harmonization of
`conformal_predictor.py`, the `crop_type` route plumbing, and frontend null handling.
Provenance is documented in `docs/audits/phase-u8-2-preintegration/EXISTING_CHANGES_PROVENANCE.md`.

Five real defects were inherited from that state:

1. **D1 (high):** `calibration_sample_size = 450` was a hard-coded literal. The
   `min_n_required` guard could therefore never fire, making the CP-01
   insufficient-calibration response unreachable, while the API advertised a
   finite-sample guarantee backed by an unverified constant.
2. **D3 (high):** the group predictor calibrates on `|r|/s(A)` while the served
   path uses raw `|r|`; the thresholds (25.66 vs 45.68 m³) were presented as if
   interchangeable.
3. **Statistical overclaim:** the served interval multiplies an absolute-residual
   quantile by `s(A)`, which is *outside* the strict split-conformal construction,
   yet it was labelled "marginal statistical confidence" — i.e. a guaranteed 90%
   interval.
4. **Test gap:** the only CP-01 API test monkey-patched the predictor, so no test
   proved the production code could produce the insufficient-calibration response.
5. **No frontend coverage:** zero of the 12 pre-existing frontend test files
   referenced `conformal` at all.

---

## 3. Implementation Changes

### 3.1 `backend/app/ml/conformal_predictor.py` (rewritten)

* Added `CalibrationProvenance` (frozen dataclass) and `load_calibration_provenance()`,
  which reads `conformal.q_hat_m3`, `conformal.q_norm_m3`, `conformal.confidence_level`
  and `dataset.n_val` from `evaluation_results.json`, validating each field.
* The calibration sample size is now **derived from the artifact**; it is never invented.
  When the artifact or `n_val` is missing, the size is `None` and the provenance source
  is `fallback_default` — the threshold stays usable but no guarantee is claimed.
* `minimum_calibration_size()` and `finite_sample_order_statistic_index()` are exported
  helpers with the floating-point boundary bug fixed (see §5).
* `ConformalPredictor` keeps `use_normalized=False` (Branch B physical default),
  keeps `_load_q_hat_from_artifacts()` as a compatible shim, and exposes a single
  `threshold` property as the source of truth.
* `predict_interval()` now distinguishes four states: valid, invalid threshold,
  insufficient calibration, and unknown calibration size — each with distinct
  metadata and wording.
* New response fields: `calibration_partition`, `provenance_source`, `threshold_units`,
  `interval_construction`, `required_calibration_size`, `area_scale_factor`,
  `guarantee_status`.

### 3.2 `backend/app/ml/group_conformal.py` (rewritten, Branch A semantics preserved)

* Global threshold and `global_n` now default from artifact provenance instead of
  hard-coded `25.6610 / 450`; `global_k` is computed rather than asserted as `406`.
* Added input validation for mismatched `residuals` / `scales` / `groups` lengths,
  explicit empty-group and empty-calibration handling.
* Added `threshold_units`, `interval_construction`, `guarantee_status`,
  `required_calibration_size`, `area_scale_factor`, `calibration_partition`,
  `provenance_source` to every result.
* Group-specific interpretation no longer reads as a proof of conditional coverage;
  it states the within-group exchangeability requirement and representativeness caveat.
* Uncalibrated use is reported as `CALIBRATION_NOT_RUN` with an `unverified` guarantee.

### 3.3 `backend/app/ml/predictor.py`

* The pipeline call now forwards `crop_type`, so `conformal_interval.crop_type` is
  populated consistently with the standalone API route (previously always `null`).

### 3.4 Frontend

* `frontend/src/types/api.ts`: added `ConformalInterval` plus `ConformalCoverageType`,
  `ConformalStatus`, `ConformalGuaranteeStatus`, `ConformalThresholdUnits` unions.
* New `frontend/src/components/predictions/ConformalIntervalNote.tsx`: renders the four
  states with the required wording, refuses to print a null or non-finite bound as an
  interval, and avoids individual-probability phrasing.
* `frontend/src/pages/PredictionsPage.tsx`: the inline conditional block was replaced by
  the component; layout and styling are unchanged.

### 3.5 Tests added

| File | Tests | Purpose |
| :--- | ---: | :--- |
| `backend/tests/test_conformal_calibration_provenance.py` | 85 (new) | D1 provenance matrix, CP-01 boundaries, D3 units |
| `backend/tests/test_conformal_api_serialization.py` | 8 (was 4) | real endpoint, real predictor, RFC 8259 |
| `backend/tests/test_group_conformal_remediation.py` | 13 (updated) | honest wording + guarantee metadata |
| `frontend/src/tests/ConformalInterval.test.tsx` | 18 (new) | every UI state |

---

## 4. Verification Summary

| Gate | Command | Result |
| :--- | :--- | :--- |
| Backend suite | `python -m pytest -q -p no:cacheprovider --no-header` | **968 passed**, 0 failed, 0 skipped, 0 errors, 5 warnings, 71.75 s |
| Frontend suite | `npx vitest run` | **115 passed / 13 files**, 0 failed, 60.37 s |
| TypeScript | `npx tsc -b` | exit 0 |
| Production build | `npm run build` | success, 1.25 s |
| Lint | `npx oxlint` | 0 errors, 14 warnings (pre-existing style) |
| Model artifacts | SHA-256 × 43 | **identical before/after** |

Details: `REGRESSION_TEST_RESULTS.md`, `MODEL_ARTIFACT_INTEGRITY.md`.

---

## 5. Defect Fixed During Implementation

`minimum_calibration_size()` initially computed `ceil((1 - α)/α)`, which returns **10**
for α = 0.10 because `0.9 / 0.1 == 9.000000000000002` in binary floating point —
an off-by-one that would have rejected a valid `n = 9` boundary. Fixed with an explicit
epsilon and covered by `test_minimum_calibration_size`.

The order-statistic index itself (`ceil((n+1)(1-α))`) was **not** affected: `10 * 0.9`
rounds to exactly `9.0`, which is why the Branch A boundary test already passed.

---

## 6. What Is and Is Not Claimed

**Claimed**

* The served threshold is loaded from an artifact and is the exact value recorded there.
* 450 is the real calibration partition size, taken from the artifact's own dataset block,
  and it is the *validation* split — not the train (2099) or test (451) size.
* k > n is handled without clamping; the interval becomes explicitly unavailable.
* Group fallback is transparent; no group-conditional guarantee is asserted.
* API responses are strict RFC 8259 JSON with `null` for non-finite bounds.

**Not claimed**

* That the served area-scaled interval carries a formal finite-sample guarantee.
* That 45.68 m³ is the exact 406th order statistic (it is not; see §7).
* That U7.5 independently audited *this* integrated Branch B implementation.
* Any field, regional or scientific validation of the synthetic dataset.
* Production readiness.

---

## 7. Known Statistical Limitations (summary)

1. The artifact threshold **45.68 m³ is not reproducible as the exact order statistic**;
   recomputation on the seeded calibration split gives **44.584 m³** (XGBoost) /
   **44.484 m³** (RandomForest). The artifact value is ~2.5% higher and therefore
   conservative. It was **not** changed, because artifacts must remain byte-identical
   and the deployed behaviour must not silently shift.
2. The served physical path multiplies by `s(A)`, so it is labelled
   `heuristic_area_scaled_no_finite_sample_guarantee`. Empirically it is *over*-covered
   (97.34% on the held-out test split), not under-covered.
3. `min_group_size` remains a heuristic, not a coverage guarantee.
4. Historical documentation contains a dataset-size inconsistency (model card: 3,601
   records / 2,700 train; artifact: 3,000 / 2,099 train). Both agree on `n_cal = 450`.

Full detail: `CONFORMAL_STATISTICAL_VALIDATION.md`,
`CALIBRATION_PROVENANCE_AND_UNITS.md`, `REMAINING_LIMITATIONS.md`.

---

## 8. Final Verdict

```text
================================================================================
FINAL PHASE U8.2 VERDICT:

      U8.2B — COMPLETE WITH DOCUMENTED STATISTICAL LIMITATIONS
================================================================================
```

**Why U8.2B and not U8.2A:** every acceptance criterion in the U8.2 mandate is met and
regression-verified, but two statistical limitations are inherent to *not* regenerating
artifacts: the served threshold differs from the exact recomputed order statistic by
~2.5%, and the served area-scaled construction is not a strict split-conformal
guarantee. Both are now labelled explicitly in code, in the API payload and in the UI,
which is the honest maximum achievable without authorization to retrain or rewrite
model artifacts.

**Why not U8.2C / U8.2D:** no required work is outstanding, no test fails, nothing is
blocked, and no incompatible threshold was wired into production.

---

## 9. Preserved and Not Performed

Preserved in full: all nine pre-existing worktree paths, including
`backend/tests/test_conformal_api_serialization.py` and
`docs/audits/phase-u8-1-integration-feasibility/`.

Not performed: staging, committing, pushing, branching, rebasing, cherry-picking,
resetting, cleaning, stashing, merging, PR creation, deployment, model retraining,
artifact regeneration, dependency changes.
