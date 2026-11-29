# AquaMedi AI — Git and Change Integrity (U8.3)

**Document ID:** `GIT_AND_CHANGE_INTEGRITY.md`
**Mode:** read-only commands only (`git rev-parse`, `status`, `diff`, `show`, `log`, `ls-tree`).

---

## 1. Identity Verification

| Item | Expected | Observed | Status |
| :--- | :--- | :--- | :---: |
| Branch | `fix/submission-audit-2026-11-22` | `fix/submission-audit-2026-11-22` | ✅ |
| HEAD | `54e743d2031c7b46f02a10ff8dcb93fa5992555f` | `54e743d2031c7b46f02a10ff8dcb93fa5992555f` | ✅ |
| Common base | `f4d573d42929aca616c9f3f72b084f5e3514673d` | `f4d573d42929aca616c9f3f72b084f5e3514673d` | ✅ |
| Source branch tip | `a76f410017ac7c4b9b24b49fd56e6422abbe2a5d` | `a76f410017ac7c4b9b24b49fd56e6422abbe2a5d` | ✅ |
| Staged changes | none | none (`git diff --cached` empty) | ✅ |
| Stash entries | none | none | ✅ |
| Merge/rebase in progress | none | none | ✅ |

`git log -1` still reads `54e743d chore: archive root report files reintroduced by merge`.
U8.2 claimed and this audit confirms: **no commit, branch, tag, push, merge or PR change occurred.**

---

## 2. Tracked Modifications (8)

| File | +/− |
| :--- | ---: |
| `backend/app/ml/conformal_predictor.py` | +355 / −58 |
| `backend/app/ml/group_conformal.py` | +313 / −28 |
| `backend/tests/test_group_conformal_remediation.py` | +168 / −0 |
| `frontend/src/types/api.ts` | +51 / −5 |
| `backend/tests/test_group_conformal.py` | +14 / −0 |
| `frontend/src/pages/PredictionsPage.tsx` | +2 / −5 |
| `backend/app/api/agronomy_routes.py` | +2 / −0 |
| `backend/app/ml/predictor.py` | +1 / −0 |

## 3. Untracked Additions (22 files)

**Backend tests (2)**
`backend/tests/test_conformal_api_serialization.py`,
`backend/tests/test_conformal_calibration_provenance.py`

**Frontend (2)**
`frontend/src/components/predictions/ConformalIntervalNote.tsx`,
`frontend/src/tests/ConformalInterval.test.tsx`

**Audit documentation (18)**
`docs/audits/phase-u8-2-preintegration/` (1), `docs/audits/phase-u8-2-complete-integration/` (9),
`docs/audits/phase-u8-1-integration-feasibility/` (1),
`docs/archive/audits/phase-u7-3-conformal-remediation/` (6, restored from `a76f410`).

Plus this audit's own `docs/audits/phase-u8-3-independent-audit/` (10 files).

---

## 4. Scope Containment

`git diff --name-only HEAD` returns exactly the 8 conformal-scoped files above. No file
outside the conformal surface, the prediction service, or the two frontend consumers was
touched. Specifically unchanged: authentication, authorization, database models, migrations,
`main.py`, `config.py`, schemas, `requirements*.txt`, `package.json`, Docker/compose files.

Verified diffs of the two smallest changes:

```diff
# agronomy_routes.py
+    crop_type: Optional[str] = Field(None, description="Optional crop identifier")
+        crop_type=payload.crop_type,

# predictor.py
+            crop_type=(str(validated["crop_type"]) if validated.get("crop_type") else None),
```

Both are minimal and correct. `Optional` was already imported in `agronomy_routes.py`.

---

## 5. Preservation of Pre-Existing Work

The nine paths that existed before U8.2 are all still present and still modified/untracked:

1. `backend/app/api/agronomy_routes.py` — preserved (+2 lines, unchanged by U8.3)
2. `backend/app/ml/conformal_predictor.py` — preserved and extended by U8.2
3. `backend/app/ml/group_conformal.py` — preserved and extended by U8.2
4. `backend/tests/test_group_conformal.py` — preserved (+14, one trailing newline differs from Branch A)
5. `backend/tests/test_group_conformal_remediation.py` — preserved and extended
6. `frontend/src/pages/PredictionsPage.tsx` — preserved, now delegates to the new component
7. `frontend/src/types/api.ts` — preserved and extended
8. `backend/tests/test_conformal_api_serialization.py` — preserved, rewritten to remove mock
9. `docs/audits/phase-u8-1-integration-feasibility/PHASE_U8_1_INTEGRATION_PLAN.md` — untouched

No file was reverted, deleted, stashed, or overwritten.

---

## 6. Unexpected Findings

* **`backend/app/ml/__pycache__/conformal_predictor.cpython-312.pyc` is stale** (it still
  matches the old source text). It is untracked/ignored and does not affect Git state, but it
  means the `.pyc` on disk does not correspond to the current module. Python regenerates it
  on import; no action needed for correctness.
* **Mixed line endings.** `git diff` warns that `conformal_predictor.py` and
  `test_group_conformal.py` are LF in the worktree under `core.autocrlf=true`, while
  `agronomy_routes.py` and others are CRLF. Committing will normalize; see
  `ARTIFACT_INTEGRITY_AUDIT.md` §3 for why this matters to hash auditing.
* No unexpected or out-of-scope file was found.

---

## 7. Git State at Audit End

Identical to the start: same branch, same HEAD, nothing staged, no stash, no new commit,
no reference moved. The only filesystem additions are the ten audit documents this phase
was asked to create.
