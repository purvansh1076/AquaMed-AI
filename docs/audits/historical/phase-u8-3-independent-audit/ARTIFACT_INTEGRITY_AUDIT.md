# AquaMedi AI — Artifact Integrity Audit (U8.3)

**Document ID:** `ARTIFACT_INTEGRITY_AUDIT.md`
**Date:** November 29, 2026
**Method:** SHA-256 over the working tree, over every Git blob that ever held the file, and
over line-ending-normalized variants. No artifact was modified.

---

## 1. Current State

| Check | Result |
| :--- | :--- |
| `git status` for `backend/data/models/**` | clean (no modifications) |
| `git diff HEAD -- backend/data/models/evaluation_results.json` | **empty** — worktree == HEAD |
| Working-tree SHA-256 (raw bytes) | `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d` |
| Worktree size / EOL | 4,104 bytes, **CRLF** |
| HEAD blob SHA-256 (raw) | `53f21d997f33bf6c2f7ce90058adddc225c1eb571be0d1e15cc413f28e2eeb24` |
| HEAD blob size / EOL | 3,948 bytes, **LF** |
| Worktree content == HEAD content after CRLF→LF normalization | **yes** (`53f21d99…`) |

The two values `a4285bc8…` and `53f21d99…` are the **same file content** seen through
different line endings. Neither indicates drift.

---

## 2. Resolving `85C1972F…` vs `a4285bc8…`

The file has only two commits in its entire history:

```
560ab24 feat: finalize AquaMediAI academic project        (blob 5dadbe5a…)
8e7cf9c fix(phase-3): truthful final_allocation, …        (blob d2b5102a…)
```

Recomputation of every candidate state:

| State | SHA-256 | Matches historical claim? |
| :--- | :--- | :--- |
| `560ab24` blob, LF | `36ecdce1d99f33082c21d092945843aaba8537d2ca9373a8f12ea36379d0bf8a` | no |
| `560ab24` blob, **CRLF** | **`85c1972fbc5fd32bcd9e1305bdc49dc98d7ddf57bc68c6291ca3f7dd2bb2ecd7`** | **YES — exact** |
| `8e7cf9c` blob, LF | `53f21d997f33bf6c2f7ce90058adddc225c1eb571be0d1e15cc413f28e2eeb24` | no |
| `8e7cf9c` blob, **CRLF** | **`a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d`** | **current worktree** |

### 2.1 Conclusion

* `85C1972F…` is the SHA-256 of the **pre-`8e7cf9c`** content with Windows CRLF endings —
  exactly what a Windows working-tree hash produces, and exactly what the
  Phase-T/U5/U7.x audits recorded.
* `a4285bc8…` is the SHA-256 of the **post-`8e7cf9c`** content with CRLF — the current state.
* The file changed **once**, in commit **`8e7cf9c`** on branch B
  (`fix(phase-3): truthful final_allocation, health/error handling, honesty fixes`),
  which **appended** the block:

```diff
+  "conformal": {
+    "q_hat_m3": 45.68,
+    "q_norm_m3": 25.661,
+    "confidence_level": 0.9
+  }
```

* **U8.2 did not change the artifact.** Its before/after hashes are both `a4285bc8…`, and
  this audit independently confirms the worktree is byte-identical to HEAD.

### 2.2 Why the historical audits now look wrong

Nine earlier documents record `85C1972F…` as "EXACT MATCH" / "100% UNCHANGED"
(`phase-t`, `phase-u5`, `phase-u7-3`, `phase-u7-4`, `phase-u7-5`, `phase-u7-post-merge`).
Those statements were **true when written** — they predate `8e7cf9c`. Branch B then appended
the conformal block during its phase-3 honesty work, silently invalidating every one of
those artifact-integrity certifications. None of them was updated.

This is a documentation-consistency defect, not an artifact-tampering event: the append is
recorded in Git, is intentional (it is how the served threshold reached the artifact), and
changed no model bytes.

### 2.3 The appended block carries the F3 error

The block added at `8e7cf9c` contains `q_hat_m3: 45.68`, which this audit shows to be a
mis-recording of `44.676646` (see `CALIBRATION_PROVENANCE_AUDIT.md` §5). The same block's
`q_norm_m3: 25.661` reproduces to four decimals, proving both were computed by the same
procedure. So the typo entered the repository at `8e7cf9c`, not at U8.2.

---

## 3. Full Model Directory

| Check | Result |
| :--- | :--- |
| Files hashed (`*.json` + `*.joblib` under `backend/data/models/`) | 43 |
| Changed during U8.2 | **0** |
| Changed during U8.3 | **0** |
| Retraining or regeneration performed | **none** |
| `encoders.joblib` / `rf_model.joblib` / `xgb_model.joblib` | unchanged (`bdaa3f8e…`, `84d37e0d…`, `0b320f07…`) |
| `candidate_v3_xgboost.json` (requested in U8.2 mandate) | **does not exist** — candidate-v3 is a two-stage regressor + classifier; see U8.2 `MODEL_ARTIFACT_INTEGRITY.md` §2.1 |

U8.1's §10 manifest lists five paths that do not exist in this repository
(`candidate_v3_xgboost.json`, `candidate_v3_feature_metadata.json`, root
`feature_importance.json`, `performance_comparison.json`, `pipeline_summary.json`).
It must not be used as an integrity baseline.

---

## 4. Hash-Auditing Hazard

Because the repository mixes CRLF worktree files with LF blobs (and `core.autocrlf=true`),
**a SHA-256 taken on the working tree will not equal a SHA-256 taken from `git show`** for
the same committed content. Three different-looking values for one file
(`85c1972f` / `a4285bc8` / `53f21d99`) all reduce to two content states.

Any future integrity record must state (a) whether it hashed the worktree or the blob, and
(b) the line-ending convention. Otherwise the "EXACT MATCH" failures above will recur.

---

## 5. Artifact Verdict

**No artifact drift.** 43/43 unchanged through U8.2 and U8.3. The historical
`85C1972F` → `a4285bc8` difference is fully explained by commit `8e7cf9c` (conformal block
appended) plus CRLF/LF hashing, and it predates U8.2 entirely. The appended block is the
origin of the `45.68` value that this audit identifies as a transcription error.
