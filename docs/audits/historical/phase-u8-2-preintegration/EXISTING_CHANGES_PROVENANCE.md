# AquaMedi AI — Phase U8.2 Pre-Integration: Provenance of Existing Uncommitted Changes

**Document ID:** `EXISTING_CHANGES_PROVENANCE.md`
**Phase:** U8.2 — Pre-Integration Provenance Audit (read-only)
**Repository:** `aquamedi-ai`
**Date:** November 28, 2026
**Current branch (Branch B):** `fix/submission-audit-2026-11-22` @ `54e743d2031c7b46f02a10ff8dcb93fa5992555f`
**Source branch (Branch A):** `fix/conformal-small-sample-remediation` @ `a76f410017ac7c4b9b24b49fd56e6422abbe2a5d`
**Common base:** `f4d573d42929aca616c9f3f72b084f5e3514673d`
**Status:** COMPLETE — READ-ONLY. No repository state was modified.

---

## 1. Method and Constraints

Every finding below was produced with read-only commands (`git rev-parse`, `git show`, `git diff`, `git diff --numstat`, `git status`, `grep`, file reads) plus one isolated runtime probe executed in the system temp folder against a throwaway minimal FastAPI app (see §7).

No `add`, `stash`, `reset`, `clean`, `checkout`, `commit`, `push`, `restore`, or `merge` was executed. The only filesystem mutation in the repository is the creation of this report and its parent directory, which was explicitly requested. The backend and frontend test suites were **not** run (see §10).

Pre-existing state at the start of this audit (unchanged by it):

* 7 tracked files modified and unstaged
* 2 untracked entries (1 file, 1 directory containing 1 file)
* 0 staged changes, 0 stash entries

---

## 2. Why the U8.1 Audit Appeared to Show a Clean Working Tree

This required a direct reading of `docs/audits/phase-u8-1-integration-feasibility/PHASE_U8_1_INTEGRATION_PLAN.md` rather than an assumption.

**Finding 2.1 — The U8.1 report never actually asserted a clean working tree.**
An exhaustive search for `working tree`, `worktree`, `clean tree`, `uncommitted` and `no uncommitted` across that document returns only matches for the word "Clean" used as a *merge-conflict classification* ("Auto-merging … (Clean)", "**Clean Addition**", "**Clean (Non-overlapping)**") and "cleanly" used descriptively. The document contains no Git working-tree status claim for any branch. Compare this with genuine working-tree assertions elsewhere in the repository, e.g. `docs/archive/audits/phase-u5-independent-pr-review/PHASE_U5_FINAL_RECOMMENDATION.md` ("Working Tree Status: Clean") or `docs/archive/audits/phase-u7-5-final-merge-readiness/01_GIT_AND_DIFF_INTEGRITY.md` §4 ("The Git working tree is completely clean"). U8.1 has no equivalent section.

**Finding 2.2 — The methodology was structurally blind to uncommitted state, so a clean tree was the silent default.**
Every piece of evidence U8.1 gathered is commit-to-commit or tree-to-tree:

| U8.1 evidence | What it reads | Sees unstaged edits? |
| :--- | :--- | :---: |
| `git merge-base` on SHAs (§2.3) | commit graph | No |
| `git merge-tree f4d573d 54e743d a76f410` (§4.1) | the three committed trees only | No |
| `git show <sha>:<path>` per-file diffs (§3, §4.2) | committed blobs only | No |
| The §3 inventory table ("Branch B: Unmodified (identical to base)") | committed blobs only | No |

`git merge-tree` with three explicit commit arguments never consults the index or the working tree. Consequently, any uncommitted harmonization is invisible by construction, and the "no work has started yet" reading is the automatic output — not a verified observation. The §3 table still describes `group_conformal.py`, `test_group_conformal.py` and `test_group_conformal_remediation.py` as "Unmodified (identical to base)" **on Branch B**, which remains true of commit `54e743d` and is false of the current working tree.

**Finding 2.3 — The edits did not exist yet when U8.1 ran.**
Filesystem timestamps (all `+0530`) establish the ordering without ambiguity:

```
2026-11-26 00:01:43  docs/audits/phase-u8-1-integration-feasibility/PHASE_U8_1_INTEGRATION_PLAN.md
2026-11-26 01:03:08  backend/app/ml/conformal_predictor.py
2026-11-26 01:19:02  backend/app/ml/group_conformal.py
2026-11-26 01:21:18  backend/app/api/agronomy_routes.py
2026-11-26 01:21:50  backend/tests/test_group_conformal.py
2026-11-26 01:22:48  backend/tests/test_group_conformal_remediation.py
2026-11-26 01:47:18  backend/tests/test_conformal_api_serialization.py
2026-11-26 01:49:13  frontend/src/types/api.ts
2026-11-26 01:49:57  frontend/src/pages/PredictionsPage.tsx
```

The U8.1 plan was written at 00:01 and every one of the eight code/test edits landed between 01:03 and 01:50 — 62 to 108 minutes later. The audit therefore could not have observed them.

**Conclusion for §2:** there is no contradiction and no dishonesty. U8.1 was a commit-graph feasibility audit whose evidence model excluded the working tree, executed roughly one hour before the harmonization work began. **The U8.1 §3 table and §4 conflict analysis should now be treated as historical**: they accurately describe commits `54e743d` and `a76f410`, but no longer describe the files on disk. Notably, U8.1 §7's statement that "on Branch B currently, those code remediations are missing" is still true of HEAD and is **already false of the working tree**.

---

## 3. Exact Diff Statistics (working tree vs HEAD `54e743d`)

`git diff --numstat` (insertions / deletions / path):

| Path | + | − | Status |
| :--- | ---: | ---: | :--- |
| `backend/app/api/agronomy_routes.py` | 2 | 0 | tracked, unstaged |
| `backend/app/ml/conformal_predictor.py` | 79 | 24 | tracked, unstaged |
| `backend/app/ml/group_conformal.py` | 229 | 23 | tracked, unstaged |
| `backend/tests/test_group_conformal.py` | 14 | 0 | tracked, unstaged |
| `backend/tests/test_group_conformal_remediation.py` | 160 | 0 | tracked, unstaged |
| `frontend/src/pages/PredictionsPage.tsx` | 7 | 1 | tracked, unstaged |
| `frontend/src/types/api.ts` | 14 | 3 | tracked, unstaged |
| `backend/tests/test_conformal_api_serialization.py` | 107 (new file) | — | **untracked** |
| `docs/audits/phase-u8-1-integration-feasibility/PHASE_U8_1_INTEGRATION_PLAN.md` | 340 (new file) | — | **untracked** |

---

## 4. File-by-File Classification

### 4.1 `backend/app/ml/group_conformal.py` — **VERBATIM PORT FROM BRANCH A (U7.3 CP-01/CP-02)**

`git diff a76f410 -- backend/app/ml/group_conformal.py` produces **empty output**: the working-tree file is byte-identical to Branch A's blob.

Diff vs HEAD is a near-total rewrite (+229/−23): the 46-line Phase-E stub becomes a 252-line implementation. Content:

* `_finite_sample_order_statistic_index(n, alpha)` — returns `k = ceil((n+1)(1−α))`, and returns `None` when `k > n` (the CP-01 fix; no clamping to 1.0).
* `_finite_sample_quantile_level(n, alpha)` — now `Optional[float]`, `None` on insufficiency; signature-compatible with the pre-existing test that called it.
* `_compute_conformal_quantile(scores, alpha)` — exact discrete order statistic `sorted[k−1]` instead of `np.quantile` interpolation; filters non-finite scores; returns `(inf, n, None)` when insufficient.
* New state: `group_n`, `group_k`, `global_n = 450`, `global_k = 406`, `is_calibrated`.
* `calibrate()` — computes global then per-group thresholds, records sample sizes, skips groups whose quantile is non-finite, rebuilds `self._base`.
* `predict_interval()` — full CP-02 metadata (`coverage_type` ∈ {`group_specific`, `marginal_fallback`, `unavailable`}, `group_conditional_guarantee`, `calibration_source`, `calibration_sample_size`, `fallback_reason` ∈ {`INSUFFICIENT_GROUP_SAMPLE_SIZE`, `INSUFFICIENT_CALIBRATION_DATA`, `UNKNOWN_GROUP`, `NO_GROUP_SPECIFIED`}, `status`, method string, interpretation).
* Adds module-level `group_conformal_predictor` singleton (absent at HEAD).

### 4.2 `backend/tests/test_group_conformal_remediation.py` — **VERBATIM PORT FROM BRANCH A**

`git diff a76f410 -- backend/tests/test_group_conformal_remediation.py` produces **empty output**: byte-identical to Branch A.

Test-function count: HEAD = 3, working tree = 13, Branch A = 13. Ten test functions added: `test_finite_sample_level_insufficient_sample_size`, `test_finite_sample_level_exact_boundary`, `test_finite_sample_level_various_alphas`, `test_insufficient_calibration_data_predict_interval`, `test_group_conformal_undersized_group_fallback`, `test_group_conformal_no_group_specified`, `test_group_conformal_group_specific_guarantee`, `test_exact_discrete_order_statistic_vs_interpolation`, `test_ties_and_non_finite_scores`, `test_conformal_predictor_transparency_metadata`. Two pre-existing tests (`unknown_group_fallback`, and the file-level imports) were extended with CP-02 assertions.

### 4.3 `backend/tests/test_group_conformal.py` — **BRANCH A PORT, semantically identical**

Diff vs Branch A: one deletion only — the trailing blank line at end of file. Content is otherwise identical.
Diff vs HEAD (+14/−0): CP-02 assertions added to `test_group_conformal_fallback` (`marginal_fallback`, `group_conditional_guarantee is False`, `calibration_source == "global"`, `fallback_reason == "INSUFFICIENT_GROUP_SAMPLE_SIZE"`, `status == "SUCCESS"`) and a new group-specific block in `test_group_conformal_large_group`. No new test functions (still 2).

### 4.4 `backend/app/api/agronomy_routes.py` — **BRANCH A PORT, BRANCH B BEHAVIOUR PRESERVED**

Diff vs Branch A is only 3 lines, and all three are Branch B content that Branch A never had:

```diff
 def get_current_weather(
-    lat: float = Query(19.0948, description="Latitude"),
-    lon: float = Query(74.7480, description="Longitude"),
+    lat: float = Query(19.0948, ge=-90.0, le=90.0, description="Latitude"),
+    lon: float = Query(74.7480, ge=-180.0, le=180.0, description="Longitude"),
+    _identity: Dict[str, Any] = Depends(require_farmer_or_expert),
 ) -> Dict[str, Any]:
```

Diff vs HEAD (+2/−0) is exactly the Branch A payload:

* `ConformalIntervalRequest.crop_type: Optional[str] = Field(None, description="Optional crop identifier")`
* `crop_type=payload.crop_type` forwarded into `conformal_predictor.predict_interval(...)`

`Optional` is already imported at HEAD, so no import change is needed. `identity` is unused in the conformal handler (pre-existing pattern; auth still enforced by `Depends`). **This is a correct, minimal, non-destructive merge.** U8.1's characterization ("Clean (Non-overlapping)") is confirmed.

### 4.5 `backend/app/ml/conformal_predictor.py` — **MANUAL HARMONIZATION (Branch A U7.3 + Branch B artefact loading) + NEW LOGIC**

This is the only genuinely merged file, and the only one that differs materially from both parents.

Diff vs Branch A (+62/−15):

* **Retains** Branch A's module docstring line about finite-sample guarantees and its `math`/`numpy` imports.
* **Adds back from Branch B:** `import json`, `from app.config import get_settings`, the entire `_load_q_hat_from_artifacts()` function, and the artifact-backed singleton `conformal_predictor = ConformalPredictor(q_hat=_load_q_hat_from_artifacts())`.
* **`__init__` is Branch B's shape, not Branch A's** — see §5.1.
* **`predict_interval()` gains a second insufficiency condition** absent from Branch A:
  ```python
  alpha = 1.0 - self.confidence_level
  min_n_required = math.ceil((1.0 - alpha) / alpha) if (0.0 < alpha < 1.0) else 1
  insufficient = (q_val is None or not np.isfinite(q_val)
                  or (self.calibration_sample_size is not None
                      and self.calibration_sample_size < min_n_required))
  ```
* **Return dict gains `point_prediction_m3`** (a second key alongside `predicted_demand_m3`, documented as a backward-compatibility alias) — Branch A emits only `predicted_demand_m3`.
* Return dict formatting differs (local `width` variable); all Branch A metadata fields preserved verbatim.

### 4.6 `frontend/src/types/api.ts` — **NEW WORK (Branch B extension), not in Branch A**

Branch A's `PredictionResponse` has **no `conformal_interval` field at all** (`git show a76f410:frontend/src/types/api.ts` confirms the interface ends at `shadow_candidate_v3_comparison`). The working tree therefore cannot be a Branch A port.

Diff vs HEAD (+14/−3) replaces the narrow three-field inline type with an optional-field schema: `predicted_demand_m3?`, `lower_bound_m3?: number | null`, `upper_bound_m3?: number | null`, `interval_width_m3?: number | null`, `confidence_level?`, `is_critical_stage?`, `crop_type?: string | null`, `coverage_type?: string`, `group_conditional_guarantee?: boolean`, `calibration_source?: string | null`, `calibration_sample_size?: number | null`, `fallback_reason?: string | null`, `status?: string`, `interpretation?`.

This implements U8.1 Step 7 correctly for null bounds.

### 4.7 `frontend/src/pages/PredictionsPage.tsx` — **NEW WORK (modifies Branch B's display), not in Branch A**

Branch A contains **no conformal display block** in this file (diff vs `a76f410` shows the whole block as an addition). Branch B introduced the block; the working tree rewrites its body (+7/−1):

```tsx
{activePrediction.conformal_interval.status === 'INSUFFICIENT_CALIBRATION_DATA'
 || activePrediction.conformal_interval.upper_bound_m3 == null ? (
  <span>(Prediction interval unavailable — insufficient calibration data)</span>
) : (
  <span>(90% {…coverage_type === 'group_specific' ? 'group' : 'marginal'} interval:
         {formatWater(lower)} – {formatWater(upper)})</span>
)}
```

### 4.8 `backend/tests/test_conformal_api_serialization.py` — **NEW WORK, untracked, no Branch A counterpart**

107 lines / 4 test functions. Exercises the real route `POST /api/v1/predictions/conformal-interval` on the real `app` from `app.main` via `TestClient`, authenticated with `tests.auth_helpers.guest_headers()` (a genuine signed JWT, not a dependency override) plus a real `POST /api/v1/auth/guest-session` token.

* `test_conformal_api_normal_success` — real call, asserts bounds bracket the point, `crop_type` pass-through, `coverage_type == "marginal"`, `calibration_sample_size == 450`, `status == "SUCCESS"`.
* `test_conformal_api_missing_crop_type` — real call, `crop_type is None`.
* `test_conformal_api_insufficient_calibration_serialization` — **mocked** (`patch("app.api.agronomy_routes.conformal_predictor.predict_interval")`), asserts 200, no `Infinity`/`NaN` tokens, and `upper_bound_m3`/`interval_width_m3` serialized as `null`.
* `test_conformal_api_unauthorized_access` — separate unauthenticated client, expects 401/403.

There is no equivalent file on Branch A or at HEAD.

### 4.9 `docs/audits/phase-u8-1-integration-feasibility/PHASE_U8_1_INTEGRATION_PLAN.md` — **NEW WORK, untracked**

The U8.1 feasibility plan itself (340 lines), never committed. Its parent directory is entirely untracked. This is the document analysed in §2.

---

## 5. Important Differences from Branch A

### 5.1 The constructor default is Branch B's, not Branch A's — and that is the correct call

| | Branch A `a76f410` | Working tree |
| :--- | :--- | :--- |
| `q_hat` | `float = DEFAULT_Q_HAT_M3` | `Optional[float] = None` |
| `q_norm` | `float = DEFAULT_Q_NORM_M3` | `Optional[float] = None` |
| `use_normalized` | **`True`** (default) | **`False`** (default), + moved after `confidence_level` |
| `calibration_sample_size` | `int = 450` | `Optional[int] = 450` |
| Unused parameter is `None`d | Yes (`if use_normalized: self.q_hat = None`) | **No** — both `q_hat` and `q_norm` always populated |

This is the single most consequential divergence, and it is the *right* one: U8.1 §2.2/§6 flagged that Branch A's `use_normalized=True` default would silently switch the served predictor from physical m³ (`q_hat = 45.68`) to a dimensionless normalised quantile (`q_norm = 25.66`), contradicting Branch B's served-model honesty work. The working tree adopts Branch A's math and metadata while keeping Branch B's physical default.

### 5.2 Behavioural divergences from Branch A beyond the constructor

| # | Divergence | Assessment |
| :--- | :--- | :--- |
| 1 | `_load_q_hat_from_artifacts()` and the artifact-backed singleton are **retained** (Branch A deletes Section B's loader entirely and uses a bare `ConformalPredictor()`) | Correct; this is the specific regression U8.1 §9 Step 2 warned about |
| 2 | Insufficiency now also triggers on `calibration_sample_size < min_n_required` | **New**, not in Branch A |
| 3 | Insufficiency includes `q_val is None` | New but **unreachable** (see D2) |
| 4 | Success/unavailable dicts emit `point_prediction_m3` in addition to `predicted_demand_m3` | New; additive and backward-compatible |
| 5 | `q_norm` is populated even when `use_normalized=False` (Branch A sets it to `None`) | Harmless, but removes a guard rail that used to prevent normalised/physical confusion |
| 6 | `agronomy_routes.py` keeps Branch B's weather lat/lon bounds and auth dependency | Correct; Branch A had regressed these |
| 7 | Frontend `PredictionResponse` / `PredictionsPage` work has **no Branch A ancestor** | New scope beyond the U7.3 remediation |

### 5.3 Unit duality that the harmonization does *not* resolve

`group_conformal.py` is byte-identical to Branch A, so it still calibrates and serves **normalised** quantiles (`self.global_q = DEFAULT_Q_NORM_M3 = 25.6610`, `use_normalized=True`, `global_n = 450`, `global_k = 406`), while the served global path is **physical** (`q_hat = 45.68` from `evaluation_results.json`, `use_normalized=False`). Both multiply by the same area scale `0.8 + 0.2·clamp(A, 0.5, 5.0)`, so both yield m³, but they are calibrated on different nonconformity scores and are **not interchangeable**. See D3.

---

## 6. Requirement-by-Requirement Findings

### 6.1 (Item 6) Does the change preserve Branch B's artifact-derived `q_hat` loading and physical-unit behaviour? — **YES**

Verified in `backend/app/ml/conformal_predictor.py` at the current HEAD state of the file:

* `_load_q_hat_from_artifacts()` is intact and unmodified, including the double-key fallback (`conformal.q_hat_m3`, then `conformal_q_hat_m3`) and the documented fail-open to `DEFAULT_Q_HAT_M3 = 45.68` with a warning.
* The module singleton is still `conformal_predictor = ConformalPredictor(q_hat=_load_q_hat_from_artifacts())` — **not** the bare `ConformalPredictor()` that Branch A would have installed.
* `use_normalized` still defaults to `False`, so `q_val = self.q_hat` → physical m³, consistent with Branch B's absolute-residual calibration.
* The artefact genuinely supplies the value: `backend/data/models/evaluation_results.json` → `"conformal": {"q_hat_m3": 45.68, "q_norm_m3": 25.661, "confidence_level": 0.9}`.
* Downstream consumers (`app/ml/predictor.py:281`, `app/services/scenario_service.py:116`, `app/api/agronomy_routes.py:85`) are unchanged and still compatible: `PredictionResult.conformal_interval` is `Optional[Dict[str, Any]]`, so the extra keys are additive.

**Caveat:** `calibration_sample_size = 450` is *not* read from the artefact (the artefact records no sample count). See D1.

### 6.2 (Item 7) Is the frontend null-interval handling complete? — **COMPLETE FOR THE TWO DOCUMENTED CASES, WITH THREE GAPS**

Complete:

* `upper_bound_m3?: number | null` and `interval_width_m3?: number | null` are correctly nullable in `types/api.ts` (U8.1 Step 7 satisfied).
* `PredictionsPage` branches on both `status === 'INSUFFICIENT_CALIBRATION_DATA'` **and** `upper_bound_m3 == null`, so it degrades gracefully whether the backend flags the status, nulls the bound, or does both.
* `formatWater` already accepts `number | null | undefined` and renders `'—'`, so no crash path remains.
* `conformal_interval` itself is optional/nullable and the render is guarded by `&&`.

Gaps:

1. **`margin_fallback` is flattened into "marginal"** — the label ternary only distinguishes `group_specific` from everything else. A `marginal_fallback` (a group that was silently downgraded) is displayed identically to a genuine `marginal` prediction, so the CP-02 transparency the backend now emits is lost at the last mile. Currently latent because `predictor.py` never passes a `group`; it becomes a real defect the moment U8.2 wires the group predictor into the pipeline.
2. **No `Number.isFinite` guard.** `formatWater` checks `null`/`undefined`/`NaN` but not `Infinity`; a non-JSON path delivering `inf` would render "Infinity m³". Not reachable over HTTP today (§7), so this is defence-in-depth only.
3. **Zero test coverage.** `grep -rln "conformal" frontend/src --include=*.test.ts*` returns **nothing**; the 12 existing test files in `frontend/src/tests/` never exercise `conformal_interval` at all — neither the normal display, the null-bound branch, nor the unavailable message.

Typing is also loose: `status?: string` and `coverage_type?: string` are bare strings rather than unions, so `tsc` will not catch a backend rename.

### 6.3 (Item 8) Do the API serialization tests exercise the actual FastAPI endpoint? — **PARTLY**

**Yes for 3 of 4 tests.** `test_conformal_api_normal_success`, `test_conformal_api_missing_crop_type` and `test_conformal_api_unauthorized_access` perform real `TestClient` calls against the real `app` imported from `app.main`, through the real router (`app.include_router(agronomy_router, prefix="/api/v1")` — `main.py:140`), real request validation (`ConformalIntervalRequest`), and real JWT authentication (`tests.auth_helpers.guest_headers()` mints a signed token with the app's own `create_access_token`; no `dependency_overrides` exist anywhere, so this is not a bypass). The URL `/api/v1/predictions/conformal-interval` matches the mounted prefix + router path.

**No for the one test that matters most for CP-01.** `test_conformal_api_insufficient_calibration_serialization` monkey-patches `app.api.agronomy_routes.conformal_predictor.predict_interval` with a hand-written dict. It therefore verifies **HTTP transport serialization of an already-infinite dict**, not that the real predictor produces that dict. Its docstring ("CP-01 verification across HTTP transport") overstates the scope. It is still a valuable test — it pins the wire contract and the RFC 8259 behaviour — but the CP-01 path has no end-to-end test.

There is also no test for the case where the route itself 500s, and no test that `crop_type` propagates into the *interpretation*/metadata beyond the echo field.

### 6.4 (Item 9) Has U8.2 integration work already been partially performed? — **YES, SUBSTANTIALLY**

Mapped against the U8.1 §9 nine-step plan:

| U8.1 step | Status in working tree |
| :--- | :--- |
| 1. Port `group_conformal.py` from `a76f410` | **DONE** — byte-identical |
| 2. Manually harmonize `conformal_predictor.py` | **DONE** — and correctly, preserving artefact loading + physical units |
| 3. Port `crop_type` in `agronomy_routes.py` | **DONE** — plus Branch B validations preserved |
| 4. Port the remediation test suite | **DONE** — byte-identical, 13 tests |
| 5. Port `test_group_conformal.py` metadata checks | **DONE** |
| 6. Restore `docs/audits/phase-u7-3-conformal-remediation/` (6 files) | **NOT DONE** — absent from both `docs/audits/` and `docs/archive/audits/` |
| 7. Frontend type hardening for null bounds | **DONE** — and exceeded, with null rendering |
| 8. Run full regression suites | **NOT DONE / UNKNOWN** — see §10 |
| 9. Commit unified remediation | **NOT DONE** — everything is unstaged or untracked |

**Work present that U8.1 did not plan for:** the four-test API serialization suite, the `point_prediction_m3` alias, the `min_n_required` insufficiency guard, the `PredictionsPage` unavailable-interval UI, and the U8.1 plan document itself sitting untracked.

**Work U8.1 flagged that remains open:** the six U7.3 dossiers, without which `docs/archive/audits/phase-u7-5-final-merge-readiness/` (which certifies that remediation, and whose §04 asserts the serialization contract) still contradicts the committed code — though it no longer contradicts the working tree.

---

## 7. Serialization Risk: Verified, Not Assumed

U8.1 §5.3 and U7.5 `04_API_SERIALIZATION_AND_CONSUMER_AUDIT.md` §2 both claim `float('inf')` becomes JSON `null`. Because the untracked test depends on that claim, it was verified empirically in the system temp folder against a throwaway minimal app using this project's interpreter (`backend/.venv`, FastAPI 0.119.1 / Starlette 0.48.0 / Pydantic 2.13.5) — no repo code, no repo files touched:

```
POST /annotated  (handler annotated  -> Dict[str, Any], returns float('inf'))
  STATUS 200 BODY {"lower_bound_m3":0.0,"upper_bound_m3":null,"interval_width_m3":null}

POST /probe      (handler with NO return annotation, returns float('inf'))
  RAISED ValueError: Out of range float values are not JSON compliant: inf

jsonable_encoder({"u": inf})                  -> {'u': inf}      # no coercion
TypeAdapter(Dict[str, Any]).dump_python(mode="json") -> {'u': None}   # coerced
TypeAdapter(Dict[str, Any]).dump_python()            -> {'u': inf}    # not coerced
```

**Result: the claims are correct, and the untracked test's expectations are achievable.** `compute_conformal_interval` is annotated `-> Dict[str, Any]`, so FastAPI builds a response field and routes the payload through Pydantic's JSON-mode dump, which maps non-finite floats to `None` before `JSONResponse` (which uses `allow_nan=False`) sees them.

**But the invariant is fragile and undocumented.** The safe behaviour depends entirely on that return annotation (or an explicit `response_model`). If U8.2 ever changes the handler to return a bare `dict` without annotation, hands back a pre-built `JSONResponse`, or moves the payload into a model that dumps in Python mode, `float('inf')` will reach `json.dumps(allow_nan=False)` and the endpoint will crash — the `@app.exception_handler(Exception)` in `main.py:107` would turn it into a 500, and `TestClient(raise_server_exceptions=True)` would raise `ValueError` instead of returning a response. This should be recorded as a contract to preserve, and tested (the current mocked test would *pass* even if the annotation were removed, because the mock is what returns `inf`… it would in fact fail, but only incidentally).

---

## 8. Defects and Missing Tests

| ID | Severity | Finding |
| :--- | :--- | :--- |
| **D1** | **High (honesty)** | `calibration_sample_size = 450` is hard-coded, not derived. `evaluation_results.json` carries only `q_hat_m3`, `q_norm_m3`, `confidence_level` — no sample count. Because of that constant, the `calibration_sample_size < min_n_required` guard (`min_n_required = 9` at α=0.10) can **never** fire in the served path, so the CP-01 "insufficient calibration" response is unreachable in production and the API's advertised "finite-sample guarantee, N=450" is asserted rather than verified. `group_conformal.py` compounds this with hard-coded `global_n = 450` / `global_k = 406`. |
| **D2** | Low | The `q_val is None` sub-condition is dead code: `__init__` coalesces `None` to `DEFAULT_Q_HAT_M3` / `DEFAULT_Q_NORM_M3`, and `q_val` is chosen from those two non-None attributes. |
| **D3** | **High (latent, U8.2 blocker)** | Unit duality: `group_conformal_predictor` serves normalized quantiles (`DEFAULT_Q_NORM_M3 = 25.661`, `use_normalized=True`), while the served global path is physical (`q_hat = 45.68`). The singleton is currently **dead code** — `grep` over `backend/app` shows no importer of `group_conformal` outside the module and its tests. Wiring it into `predictor.py`/`scenario_service.py` without unit harmonization would silently narrow intervals by roughly 44% and contradict Branch B's honesty claims. |
| **D4** | Medium | Schema asymmetry between the two predictors: `ConformalPredictor` returns `point_prediction_m3` **and** `predicted_demand_m3`; `GroupConformalPredictor` returns only `predicted_demand_m3` plus a `group` key that is absent from the TypeScript `conformal_interval` type. A unified U8.2 response schema will have to reconcile both. |
| **D5** | Medium | CP-02 transparency is lost in the UI: `coverage_type === 'group_specific' ? 'group' : 'marginal'` renders `marginal_fallback` as plain "marginal", and `fallback_reason` / `calibration_source` are never surfaced. |
| **D6** | Low | `status?: string` / `coverage_type?: string` in `types/api.ts` are untyped strings, not unions — no compile-time protection. |
| **D7** | **Medium (coverage)** | No frontend test references `conformal` at all (0 of 12 test files). The new null/unavailable branches in `PredictionsPage` are entirely untested. |
| **D8** | Medium | The one CP-01 API test mocks the predictor, so no test proves the real predictor's `inf` payload crosses the wire; the test name/docstring overstate coverage. |
| **D9** | Medium (documentation) | U8.1 §11 predicts "**872** passed (865 baseline + 7 new edge-case tests)". Reality: the remediation file gains **10** test functions (3 → 13) and the new serialization file adds **4** more. Either the 865 baseline or the +7 delta is wrong; a 872 gate will not match an actual run. U8.1's other numbers are also stale (it reports "95 frontend tests", U7.5 reports "95", while 12 test files exist). |
| **D10** | Low | `predictor.py:281` calls `predict_interval()` without `crop_type`, so pipeline-embedded `conformal_interval` blocks always carry `crop_type: null` even though the API route accepts one. Divergent behaviour between the two entry points. |
| **D11** | Low (housekeeping) | Mixed line endings. `conformal_predictor.py` and `test_group_conformal.py` are LF in the worktree under `core.autocrlf=true` (Git warns it will convert), `agronomy_routes.py` is CRLF. Committing now risks whole-file line-ending churn in later diffs. |
| **D12** | Info | U8.1's own deliverable and directory are untracked, as is the new test file — so none of this work exists in history yet. |

**No conflicting or destructive edits were found.** No Branch B behaviour was removed: the arttifact loader, the `use_normalized=False` default, the RBAC dependency, the weather lat/lon bounds, and the `PredictionResult` contract are all intact. `PredictionResult.conformal_interval` being `Dict[str, Any]` means the added keys cannot break existing consumers, and the only consumer that inspects specific keys (`PredictionsPage`) was updated in the same change set.

---

## 9. Can These Changes Be Safely Preserved as the U8.2 Starting Point?

**VERDICT: YES — preserve in place. Do not discard, stash, or revert any of the nine paths.**

Justification:

1. **Correctness of the merge.** The two files that constitute the bulk of the remediation (`group_conformal.py`, `test_group_conformal_remediation.py`) are byte-identical to Branch A, i.e. the independent U7.5-verified implementation was ported without modification. No hand-editing risk was introduced there.
2. **Branch B's invariants survive.** The one file that needed manual harmonization preserves both artefact-derived `q_hat` loading and the physical-unit default; the route keeps Branch B's auth and validation; the frontend keeps Branch B's display and gains null safety.
3. **Diffs are small and reviewable.** +505/−51 across 7 tracked files, plus one 107-line test file. Every hunk maps to a U8.1 §9 step or an identified gap; nothing is unexplained.
4. **No unresolved conflict markers, duplicated definitions, or deleted Branch B code** were found in any file.
5. **The serialization precondition is satisfied and was verified**, not merely assumed.

Conditions on preservation (these are prerequisites for *building on* the snapshot, not reasons to discard it):

* **C1 — Checkpoint before further edits.** This is the only copy of a working harmonization and it exists solely in the working tree, on a branch whose upstream is a different commit. Any `checkout`, `stash`, `reset` or accidental `clean` destroys it irrecoverably.
* **C2 — Resolve D3 before wiring the group predictor.** Do not connect `group_conformal_predictor` to `predictor.py` or `scenario_service.py` while it calibrates normalised scores and the served path uses physical ones.
* **C3 — Settle D1 before publishing the N=450 claim.** Either derive `calibration_sample_size` from a recorded artefact field, or soften the interpretation string so it does not assert a sample size the artefact doesn't certify.
* **C4 — Do not change the conformal route's return annotation** without adding an explicit non-finite-sanitising step (§7).
* **C5 — Step 6 of U8.1 remains outstanding**: the six `phase-u7-3-conformal-remediation` dossiers must be restored before U8.1/U7.5 documentation can be called reconciled.

**Answer to item 10: yes, safe to preserve — as an uncommitted, unverified-in-CI checkpoint whose provenance is now documented.** It is *not* yet safe to treat as validated: no test suite has been run against it (§10), the U7.3 docs are missing, and D1/D3/D5/D7 remain open.

---

## 10. Verification Status

| Gate | Status |
| :--- | :--- |
| Full backend suite (`python -m pytest -q`) | **NOT RUN** — read-only mandate. U8.1's 872 figure is stale per D9; expect a different count (10 + 4 = 14 new test functions vs HEAD's file contents). |
| Frontend suite (`npm test -- --run`) | **NOT RUN** |
| Frontend build / `tsc` | **NOT RUN** — so the `PredictionResponse` change is type-consistent by inspection only, not compiled |
| Route reachability | **VERIFIED by inspection** — `agronomy_router` mounted at `/api/v1` (`main.py:140`), path `/predictions/conformal-interval`, `Optional` already imported |
| Artefact `/ guest-session` / auth-helper dependencies of the new test | **VERIFIED by inspection** — `tests/auth_helpers.py:31 def guest_headers`, `tests/conftest.py` seeds `JWT_SECRET_KEY`, `app/api/auth.py:83` defines `/guest-session`, `pytest.ini` sets `testpaths = tests` |
| `inf → null` wire behaviour | **VERIFIED empirically** in an isolated probe (§7) |
| Byte-identity of ported files | **VERIFIED** via `git diff a76f410 -- <path>` returning empty |

---

## 11. Recommended Next Action

**Single next step: checkpoint the working tree, then run the two suites — before any U8.2 code is written.**

1. Run the backend suite from `backend/` and the frontend suite + `npm run build` from `frontend/`, and record the true counts (do not reuse U8.1's 872/95/97 figures — see D9).
2. If green, commit the eight code/test files as one integration commit on `fix/submission-audit-2026-11-22` (this is U8.1 Step 9). If red, fix only within the conformal surface.
3. Restore the six `docs/audits/phase-u7-3-conformal-remediation/` dossiers from `a76f410` (U8.1 Step 6) and commit them with the code so documentation and code stop contradicting each other.
4. Only then open U8.2 proper, with D1 (N=450 provenance) and D3 (group unit harmonization) as its first two design decisions — D3 decided *before* any attempt to wire `group_conformal_predictor` into the served pipeline.

Do not stash, reset, or clean. The current working tree is the only carrier of this work.

---

*Read-only audit. No implementation, no staging, no branch change, no commit, no push. Awaiting explicit authorization for any of the above.*
