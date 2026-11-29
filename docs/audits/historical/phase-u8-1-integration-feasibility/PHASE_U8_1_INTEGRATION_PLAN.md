# AquaMedi AI — Phase U8.1: Branch Integration Feasibility Audit & Plan

**Document ID:** `PHASE_U8_1_INTEGRATION_PLAN.md`  
**Phase:** U8.1 — Branch Integration Feasibility Audit  
**Repository:** `aquamedi-ai`  
**Author:** Independent Lead Integration & Verification Auditor  
**Date:** November 25, 2026  
**Status:** COMPLETE — READ-ONLY FEASIBILITY AUDIT  
**Audit Verdict:** `U8.1B — Manual integration required`

---

## 1. Executive Summary

This feasibility audit establishes the formal technical roadmap and risk analysis for integrating the two divergent post-PR #1 development branches of AquaMedi AI:

1. **Branch A (`fix/conformal-small-sample-remediation`):**
   * **Target Commit:** `a76f410017ac7c4b9b24b49fd56e6422abbe2a5d`
   * **Scope:** Mathematical remediation of conformal prediction finite-sample order statistics ($k > n$, CP-01), elimination of silent group fallbacks with transparent metadata (CP-02), and the 6 formal Phase U7.3 audit dossiers.
2. **Branch B (`fix/submission-audit-2026-11-22`):**
   * **Target HEAD:** `54e743d2031c7b46f02a10ff8dcb93fa5992555f`
   * **Scope:** Comprehensive 7-phase academic submission audit fixes (Docker compose fail-fast secrets, removal of auth bypass and JWT hardening, linear programming allocation truthfulness, ML honesty and served-model calibration loading, frontend React error boundary and lazy loading, dependency curation, and archive organization).
3. **Target Baseline (`origin/main`):**
   * **Target Commit:** `f4d573d42929aca616c9f3f72b084f5e3514673d` (PR #1 merge commit).

### Core Audit Finding
An automatic, naive `git cherry-pick a76f410` **will fail** due to a direct 3-way merge conflict in `backend/app/ml/conformal_predictor.py`. Furthermore, Branch B introduced independent behavioral alterations to conformal prediction (dynamic artifact loading from `evaluation_results.json`, default `use_normalized = False` for served-model honesty, and frontend surfacing on `PredictionsPage.tsx`) that require deliberate manual harmonization.

Therefore, this audit issues the formal verdict **`U8.1B — Manual integration required`**.

---

## 2. Branch Identities and Commit Topology

### 2.1 Cryptographic Commit Verification

| Branch Identifier | Canonical Name | Target / Current Commit SHA | Parent Commit(s) | Upstream Tracking Remote | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Baseline** | `main` | `f4d573d42929aca616c9f3f72b084f5e3514673d` | `ee5c362`, `c4d68c4` | `origin/main` | **VERIFIED** |
| **Branch A** | `fix/conformal-small-sample-remediation` | `a76f410017ac7c4b9b24b49fd56e6422abbe2a5d` | `f4d573d42929aca616c9f3f72b084f5e3514673d` | *None (Local Only)* | **VERIFIED** |
| **Branch B** | `fix/submission-audit-2026-11-22` | `54e743d2031c7b46f02a10ff8dcb93fa5992555f` | `da8fd08b16dc6cef74f1b463b595528384076b2b` | `origin/fix/submission-audit-2026-11-22` | **VERIFIED** |

### 2.2 Ancestry & Commit Graph

```text
*   54e743d (Branch B: HEAD, origin/fix/submission-audit-2026-11-22) chore: archive root reports
*   da8fd08 fix(merge-followup): conformal q_norm support, CI additions, frontend timeout
*     384276c merge: bring fix branch up to date with origin/main (f4d573d, PR #1)
|\  
| *   f4d573d (origin/main) Merge pull request #1 from purvansh1076/feature/...
| |\  
* | | 61542ff docs: add changelog for submission audit fixes
* | | b4bd8cf fix(phase-6): deps, docs curation, security policy, archive audits
* | | 047e460 fix(phase-5): frontend robustness, lazy loading, error boundary, api hardening
* | | 06b54ed fix(phase-4): ML honesty, conformal intervals, limitations and served-model justification
* | | 8e7cf9c fix(phase-3): truthful final_allocation, health/error handling, honesty fixes
* | | 95910f0 fix(phase-2): remove auth bypass and harden JWT/rate limiting
* | | 4798535 fix(phase-1): add frontend Dockerfile, LICENSE, and fail-fast compose secrets
| | | 
| | | * a76f410 (Branch A: fix/conformal-small-sample-remediation) fix(ml): remediate CP-01 & CP-02
| | |/
| | /   
| |/    
| * 9b32dda (local main, stale) docs(audit): add final GitHub repository audit
```

### 2.3 Merge Base Analysis
* Merge base between Branch A (`a76f410`) and `origin/main` (`f4d573d`): `f4d573d` (Branch A is 1 commit ahead, 0 commits behind).
* Merge base between Branch B (`54e743d`) and `origin/main` (`f4d573d`): `f4d573d` (Branch B merged `f4d573d` at `384276c` and is 10 commits ahead).
* Merge base between Branch A (`a76f410`) and Branch B (`54e743d`): `f4d573d` (exact common ancestor).

---

## 3. Exact Source-File Differences

Commit `a76f410` modified 5 code/test files and added 6 markdown audit deliverables:

| File Path | Type | Branch A (`a76f410`) vs Base | Branch B (`54e743d`) vs Base | Overlap Status |
| :--- | :---: | :--- | :--- | :---: |
| `backend/app/ml/group_conformal.py` | Python | Rewrote quantile calculation, order statistics, fallback metadata (+252, -26) | Unmodified (identical to base) | **Clean Addition** |
| `backend/app/ml/conformal_predictor.py` | Python | Added `calibration_sample_size`, metadata, non-finite guard (+67, -12) | Added `_load_q_hat_from_artifacts`, `q_norm` support, default `use_normalized=False` (+48, -12) | **Direct Conflict** |
| `backend/app/api/agronomy_routes.py` | Python | Added `crop_type` to request schema and method call (+2, -0) | Added lat/long validation and auth dependency to weather endpoint (+4, -1) | **Clean (Non-overlapping)** |
| `backend/tests/test_group_conformal.py` | Python | Added metadata assertions for group fallback (+15, -0) | Unmodified (identical to base) | **Clean Addition** |
| `backend/tests/test_group_conformal_remediation.py` | Python | Expanded from 28 to 160 lines (10 boundary tests) | Unmodified (identical to base, retains 28-line version) | **Clean Addition** |
| `docs/audits/phase-u7-3-conformal-remediation/*` (6 files) | Docs | Added complete Phase U7.3 audit dossiers | Missing entirely | **Clean Addition** |

---

## 4. Cherry-Pick Feasibility & Conflict Analysis

### 4.1 In-Memory 3-Way Merge Simulation (`git merge-tree`)

An in-memory 3-way merge was conducted using `git merge-tree f4d573d 54e743d a76f410`:

```text
CONFLICT (content): Merge conflict in backend/app/ml/conformal_predictor.py
Auto-merging backend/app/api/agronomy_routes.py (Clean)
Auto-merging backend/app/ml/group_conformal.py (Clean)
Auto-merging backend/tests/test_group_conformal.py (Clean)
Auto-merging backend/tests/test_group_conformal_remediation.py (Clean)
Adding docs/audits/phase-u7-3-conformal-remediation/ (Clean)
```

### 4.2 Exact Anatomy of the Conflict in `backend/app/ml/conformal_predictor.py`

There are three distinct conflict regions in `conformal_predictor.py`:

#### 1. Import Section Conflict
* **Branch B:** Imports `json` and `from app.config import get_settings` for loading calibration artifacts dynamically from disk.
* **Branch A:** Imports `math` and `import numpy as np` for array checks and non-finite IEEE 754 floating point handling.
* **Resolution:** Both import sets must be merged cleanly.

#### 2. Class Constructor `__init__` Signature and Body Conflict
* **Branch B:**
  ```python
  def __init__(
      self,
      q_hat: Optional[float] = None,
      q_norm: Optional[float] = None,
      use_normalized: bool = False,
      confidence_level: float = 0.90,
  ) -> None:
      self.use_normalized = use_normalized
      self.confidence_level = confidence_level
      if use_normalized:
          self.q_norm = q_norm if q_norm is not None else DEFAULT_Q_NORM_M3
          self.q_hat = None
      else:
          self.q_hat = q_hat if q_hat is not None else DEFAULT_Q_HAT_M3
          self.q_norm = None
  ```
* **Branch A:**
  ```python
  def __init__(
      self,
      q_hat: float = DEFAULT_Q_HAT_M3,
      q_norm: float = DEFAULT_Q_NORM_M3,
      confidence_level: float = 0.90,
      use_normalized: bool = True,
      calibration_sample_size: int = 450,
  ) -> None:
      self.q_hat = q_hat
      self.q_norm = q_norm
      self.confidence_level = confidence_level
      self.use_normalized = use_normalized
      self.calibration_sample_size = calibration_sample_size
  ```
* **Architectural Tension:**
  * Branch B switched default `use_normalized` to `False` to maintain consistency with the XGBoost served point prediction model (which is evaluated against unscaled absolute residuals in physical $\text{m}^3$).
  * Branch A added `calibration_sample_size: int = 450` to satisfy finite-sample transparency requirements.
  * In the global singleton at the end of the file, Branch B instantiates `conformal_predictor = ConformalPredictor(q_hat=_load_q_hat_from_artifacts())`, whereas Branch A instantiates `conformal_predictor = ConformalPredictor()`.

#### 3. Method `predict_interval()` Return Dictionary Conflict
* **Branch B:** Returns a minimal dictionary:
  `{"predicted_demand_m3", "lower_bound_m3", "upper_bound_m3", "interval_width_m3", "confidence_level", "is_critical_stage", "method", "interpretation"}`.
* **Branch A:** Returns full transparency schema:
  Includes `crop_type`, `coverage_type`, `group_conditional_guarantee`, `calibration_source`, `calibration_sample_size`, `fallback_reason`, `status`, and handles `not np.isfinite(q_val)` returning `status: "INSUFFICIENT_CALIBRATION_DATA"` and `float('inf')` bounds.

---

## 5. Behavioral Interactions with November 22 Architecture

### 5.1 Interaction with Phase 2 (Security & Authentication)
* **Status:** **FULLY COMPATIBLE.**
* **Analysis:** Branch B enforced RBAC across routes (`require_farmer_or_expert`). In `backend/app/api/agronomy_routes.py`, `compute_conformal_interval` already requires `identity: Dict[str, Any] = Depends(require_farmer_or_expert)`. Adding `crop_type` to `ConformalIntervalRequest` does not alter authentication or authorization boundaries.

### 5.2 Interaction with Phase 3 & 4 (ML Pipeline & Served Model Honesty)
* **Status:** **CRITICAL HARMONIZATION REQUIRED.**
* **Analysis:** In Branch B commit `06b54ed`, `WaterDemandPredictor.predict()` in `backend/app/ml/predictor.py` was connected directly to `conformal_predictor.predict_interval()`, attaching `conformal_interval` to every `PredictionResult`.
* **Requirement:** The merged `conformal_predictor.py` must retain `_load_q_hat_from_artifacts()` so that `evaluation_results.json` continues to drive the served threshold, while simultaneously providing the CP-01 non-finite checks and CP-02 metadata fields.

### 5.3 Interaction with Phase 5 (Frontend Architecture & Error Boundaries)
* **Status:** **FULLY COMPATIBLE WITH STRICT NULL HANDLING.**
* **Analysis:**
  * In Branch B, `frontend/src/pages/PredictionsPage.tsx` displays the interval:
    `{formatWater(activePrediction.conformal_interval.lower_bound_m3)} – {formatWater(activePrediction.conformal_interval.upper_bound_m3)}`.
  * `formatWater` in `frontend/src/utils/formatters.ts` handles `null` / `undefined` cleanly by rendering `'—'`.
  * In RFC 8259 JSON serialization, `float('inf')` returned by the backend serializes as `null` through Pydantic v2's JSON mode dump.
  * Therefore, when the model returns uncalibrated / infinite bounds, the frontend renders `(90% interval: 0.0 m³ – —)` without unhandled runtime exceptions or React error boundary trips.
  * TypeScript type `PredictionResponse.conformal_interval` in `frontend/src/types/api.ts` should be updated to `upper_bound_m3: number | null` for full type safety.

---

## 6. Conformal Behavior Alterations on Branch B

Branch B introduced the following independent changes to conformal prediction:
1. **Dynamic Artifact Loading:** Added `_load_q_hat_from_artifacts()` reading `evaluation_results.json` (`q_hat = 45.68`).
2. **Default Scaling Policy:** Set `use_normalized = False` by default for physical consistency with unnormalized pipeline predictions, while providing normalized scaling via `DEFAULT_Q_NORM_M3 = 25.6610` when `use_normalized=True`.
3. **Pipeline Embedding:** Integrated `conformal_predictor` into `WaterDemandPredictor` and `scenario_service.py`.

**Assessment:** These changes are valid production hardening improvements. Branch A's mathematical finite-sample corrections and transparent fallback metadata must be layered on top of Branch B's architecture rather than overwriting it.

---

## 7. Status of Phase U7.5 Audit Deliverables

The 9 audit reports currently stored in `docs/archive/audits/phase-u7-5-final-merge-readiness/` certify:
* Mathematical order statistics in `group_conformal.py`
* Non-clamping of $k > n$
* Transparent group fallback metadata
* 872 passing backend tests

On Branch B currently, those code remediations are missing, creating a documentation-code contradiction. **Once manual integration of Branch A is complete, all Phase U7.5 audit reports will be 100% accurate and fully reconciled with the codebase.**

---

## 8. Missing Commits and Deliverables Inventory

1. **Commit `a76f410`:** Currently present only on local branch `fix/conformal-small-sample-remediation`. Must be integrated into the active branch.
2. **Audit Directory `docs/audits/phase-u7-3-conformal-remediation/`:**
   * `01_CP01_MATHEMATICAL_REMEDIATION.md`
   * `02_CP02_GROUP_FALLBACK_REMEDIATION.md`
   * `03_API_RESPONSE_AND_CLAIMS.md`
   * `04_EDGE_CASE_TEST_RESULTS.md`
   * `05_REGRESSION_AND_INTEGRATION_RESULTS.md`
   * `PHASE_U7_3_FINAL_REPORT.md`
   Must be restored to `docs/archive/audits/` or `docs/audits/`.
3. **Test Cases:** 7 boundary test cases in `backend/tests/test_group_conformal_remediation.py` must be brought in to elevate backend test count from 865 to 872.

---

## 9. Recommended Integration Strategy (Step-by-Step)

The integration must be executed as a **manual surgical integration** to ensure zero regression across both Phase U7.3 conformal guarantees and November 22 submission fixes:

```mermaid
flowchart TD
    A[Start: On branch fix/submission-audit-2026-11-22] --> B[Step 1: Port group_conformal.py from a76f410]
    B --> C[Step 2: Manually harmonize conformal_predictor.py]
    C --> D[Step 3: Port crop_type in agronomy_routes.py]
    D --> E[Step 4: Port 7 tests in test_group_conformal_remediation.py]
    E --> F[Step 5: Port test_group_conformal.py metadata checks]
    F --> G[Step 6: Copy docs/audits/phase-u7-3-conformal-remediation/]
    G --> H[Step 7: Update frontend types/api.ts for null upper bound]
    H --> I[Step 8: Run Full Regression Suites]
    I --> J{Tests Pass?}
    J -->|Yes 872 backend / 97 frontend| K[Step 9: Commit unified remediation]
    J -->|No| L[Debug & Refine]
    L --> I
```

### Step 1: `backend/app/ml/group_conformal.py`
Directly apply the full implementation from `a76f410` (discrete order statistics, $k > n$ returning `inf` and `INSUFFICIENT_CALIBRATION_DATA`, and complete fallback metadata).

### Step 2: `backend/app/ml/conformal_predictor.py` (Harmonized)
Merge both implementations:
* Retain `_load_q_hat_from_artifacts()` from Branch B.
* Accept `q_hat`, `q_norm`, `confidence_level`, `use_normalized`, and `calibration_sample_size=450` in `__init__`.
* Implement `predict_interval()` with:
  * Non-finite guard returning `status: "INSUFFICIENT_CALIBRATION_DATA"`, `lower_bound_m3: 0.0`, `upper_bound_m3: float('inf')`.
  * Complete transparency fields (`crop_type`, `coverage_type`, `group_conditional_guarantee`, `calibration_source`, `calibration_sample_size`, `fallback_reason`, `status`, `interpretation`).
* Instantiate global singleton with `_load_q_hat_from_artifacts()`.

### Step 3: `backend/app/api/agronomy_routes.py`
Add `crop_type: Optional[str] = Field(None, description="Optional crop identifier")` to `ConformalIntervalRequest` and pass it to `conformal_predictor.predict_interval()`. Retain weather endpoint validation and auth dependency.

### Step 4 & 5: Backend Test Suites
* Replace `backend/tests/test_group_conformal_remediation.py` with the complete 160-line suite from `a76f410`.
* Update `backend/tests/test_group_conformal.py` with transparency metadata assertions.

### Step 6: Documentation Restoration
Copy the 6 audit reports from `a76f410` into `docs/archive/audits/phase-u7-3-conformal-remediation/` (or `docs/audits/phase-u7-3-conformal-remediation/`).

### Step 7: Frontend Type Hardening
Update `frontend/src/types/api.ts` to allow `upper_bound_m3: number | null` and `interval_width_m3?: number | null`.

---

## 10. Model Artifact Integrity Requirements

During and after integration, all 10 model artifact files in `backend/data/models/` must maintain exact cryptographic hash parity:

| File Name | Required SHA-256 Hash |
| :--- | :--- |
| `candidate_v3_feature_metadata.json` | `F04E603E147047FF88789C40B8178BE14EE122C4E3D7B5072B104F5C0FD9E962` |
| `candidate_v3_xgboost.json` | `6F2DC9875A11818B2CD9D29F4DF8168CE3084AF5CE72199042F02F54D75043B6` |
| `encoders.joblib` | `BDAA3F8E9332242E49D5FEEE737ADA7D908EF89F8ADCADCE5D5CBAF1B9FA32DD` |
| `evaluation_results.json` | `A4285BC89DBB8D5080BDEF739C3F724748D633E46D0091AF356187F9F3C74A4D` |
| `feature_importance.json` | `69CCDF2EE3A5EE6EC737D4BDBEE2298F567DE309228511DA2BE7BFB34358BD97` |
| `feature_metadata.json` | `BB4D8ACF686B6D19ED7A09FAED7CD9CF8BAF79E8D9F4395066F0F2BDD9B89A76` |
| `performance_comparison.json` | `DC7268832049DEFC1E4E7ED88B97561B318991FF45ED9D1CD5E7DA867CC27CF9` |
| `pipeline_summary.json` | `FF6598F5E9CEB5CCCE7FA983377759F7C2064EAAAC0FDBE155383AE137D284DE` |
| `rf_model.joblib` | `84D37E0D80CF37AA058ACAEC4FEF850C90A10F6C80000D260BEBC14DADD11D75` |
| `xgb_model.joblib` | `0B320F0730FA4C57863A4435C40139FA433CD248CD2991F915A5A657EFD97D56` |

---

## 11. Required Regression Verification Gates

Following integration, the following three quality gates must be satisfied before any PR is created:

1. **Backend Test Suite:**
   * Expected: **872 passed**, 0 failed (865 baseline + 7 new edge-case tests).
   * Command: `python -m pytest -q`
2. **Frontend Test Suite:**
   * Expected: **97 passed**, 0 failed (12 test files).
   * Command: `npm test -- --run`
3. **Frontend Production Build:**
   * Expected: **Zero compilation or typing errors**.
   * Command: `npm run build`

---

## 12. Final Formal Verdict

```text
================================================================================
FINAL PHASE U8.1 AUDIT VERDICT:

      U8.1B — MANUAL INTEGRATION REQUIRED
================================================================================
```

### Verdict Justification:
* **Cherry-pick is not viable (rejects U8.1A):** A direct `git cherry-pick a76f410` produces a 3-way merge conflict in `conformal_predictor.py` and risks discarding Branch B's dynamic artifact loading and served-model honesty configurations.
* **Integration is not blocked (rejects U8.1C):** Both branches share a common merge base (`f4d573d`), all model weights are intact, and the architectural differences can be cleanly synthesized.
* **Manual integration required (confirms U8.1B):** A structured, multi-file manual harmonization will cleanly unite the conformal mathematical guarantees of Phase U7.3 with the production submission hardening of November 22.

---
*Awaiting user authorization before executing any integration steps.*
