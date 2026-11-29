# Artifact Hash History (F6)

**Problem:** audit reports quote different SHA-256 values for the same file
(`85C1972F…`, `a4285bc8…`, `53f21d99…`). This document explains the digest domains, measures the
difference, and identifies which historical figures are stale or unreproducible.

---

## 1. The three digest domains

| Domain | How it is computed | What it detects |
|:--|:--|:--|
| **Git blob id** | `git hash-object <file>` / `git rev-parse HEAD:<path>` | content as stored in the object database, **SHA-1**, LF-normalised when the file has no `.gitattributes` override |
| **Working-tree SHA-256** | `sha256sum <file>` | exact on-disk bytes, **including CRLF** on Windows |
| **Normalised-text SHA-256** | `tr -d '\r' < file \| sha256sum` | LF-normalised content, i.e. what a POSIX checkout or the git blob contains |

These are not interchangeable. A git blob id is a **SHA-1** of a `blob <len>\0<content>` header plus
content; a SHA-256 of the same bytes is a different function entirely. Comparing them is meaningless, and
comparing a CRLF working-tree hash with an LF blob hash always differs.

## 2. Measured values for `backend/data/models/evaluation_results.json`

| Measurement | Value |
|:--|:--|
| Working-tree SHA-256 (CRLF) | `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d` |
| Working-tree SHA-256 after `tr -d '\r'` | `53f21d997f33bf6c2f7ce90058adddc225c1eb571be0d1e15cc413f28e2eeb24` |
| `HEAD` blob, raw bytes | `53f21d997f33bf6c2f7ce90058adddc225c1eb571be0d1e15cc413f28e2eeb24` |
| `HEAD` blob, after `tr -d '\r'` | `53f21d99…` (identical — the blob already stores LF) |
| `HEAD` blob id (SHA-1) | `d2b5102a7dcb9cbfe31052b07c916cb807062f5f` |
| Working-tree size | 4,104 bytes |
| Blob size | 3,948 bytes |
| Difference | **156 bytes = 156 CRLF (`\r`) insertions**, one per line |

So: the file is **identical in content** to `HEAD` and differs only by line endings. `git status` reports
it as unmodified because Git normalises on checkout/commit for this path.

## 3. The pre-`conformal` revision

`evaluation_results.json` has exactly two commits in its history:

```
8e7cf9c fix(phase-3): truthful final_allocation, health/error handling, honesty fixes
560ab24 feat: finalize AquaMediAI academic project
```

`8e7cf9c` appended the five-line `conformal` block. Its parent's version:

| Measurement | Value |
|:--|:--|
| Blob id (SHA-1) at `8e7cf9c^` | `5dadbe5a42b2124e30f46eb54bd743f56491c63a` |
| Blob size | 3,850 bytes |
| SHA-256 (LF) | `36ecdce1d99f33082c21d092945843aaba8537d2ca9373a8f12ea36379d0bf8a` |
| SHA-256 (CRLF-converted) | `9d74a0547b0e794e441219bb5268a7639452f56b288579a22008010648bdd749` |

## 4. `85C1972F…` — unresolved

The U8.3 audit attributed `85C1972F…` to "the `560ab24` blob with CRLF applied". That attribution does not
hold up:

- `560ab24` is a **commit** id, not a blob id. The blob at `8e7cf9c^` is `5dadbe5a…`.
- Neither `36ecdce1…` (LF) nor `9d74a054…` (CRLF) of that revision equals `85C1972F…`.
- No revision in the current history produces `85C1972F…` for this path.

**Status: the historical digest `85C1972F…` cannot be reproduced from the repository and its provenance is
unresolved.** The *mechanism* it was offered to explain — CRLF/LF divergence inflating or changing a
SHA-256 — is real and is measured in §2; only that specific value is unexplained. It may come from an
intermediate working-tree state that was never committed, or from a different file. It should not be
cited as evidence about the current artifact.

**Stale historical hashes:** any SHA-256 recorded for a CRLF working-tree file that is compared against a
blob-derived hash, and any SHA-256 quoted for the pre-`8e7cf9c` revision (which no longer exists on disk).
The only current, correct digests for this file are the four in §2.

## 5. Artifact integrity across U8.4

| Check | Result |
|:--|:--|
| `git status --porcelain -- backend/data` | **empty** — no tracked data file modified, added or deleted |
| Tracked files under `backend/data` | 60 |
| `evaluation_results.json` | `a4285bc8…` — identical to the start-of-phase snapshot |
| `xgb_model.joblib` | `0b320f0730fa4c57863a4435c40139fa433cd248cd2991f915a5a657efd97d56` — identical |
| `rf_model.joblib` | `84d37e0d80cf37aa058acaec4fef850c90a10f6c80000d260bebc14dadd11d75` — identical |
| `encoders.joblib` | `bdaa3f8e9332242e49d5feee737ada7d908ef89f8adcadce5d5cbaf1b9fa32dd` — identical |

The four hashes above were captured **before** any edit and again **after** all edits and test runs; they
match. Because `git status -- backend/data` is empty, every one of the 60 tracked artifacts is
byte-identical to `HEAD`, not only the four named ones. An aggregate digest over all `json/joblib/csv/txt`
files under `backend/data` was also computed after the phase (`191d1ddc…`), but no pre-phase aggregate was
recorded, so it serves as a future snapshot rather than as evidence of invariance.

**No model or evaluation artifact was modified, regenerated or replaced in this phase.**

## 6. Practical rule for future audits

When quoting a hash, always state the domain:

```
file=<path> domain=<worktree|normalised|git-blob> algo=<sha256|sha1> value=<hex>
```

Otherwise the next audit will "discover" a divergence that is only a line-ending convention.
