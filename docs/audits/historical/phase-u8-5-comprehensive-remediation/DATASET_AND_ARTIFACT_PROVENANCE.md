# Dataset and Artifact Provenance

**Question:** which record counts are real, where did `3,601` come from, and why do the same files
report different hashes depending on how you look at them?

---

## 1. Dataset counts

### 1.1 The artifact-authoritative split

`backend/data/models/evaluation_results.json` → `dataset`:

| Field | Value |
|:--|--:|
| `n_total` | **3,000** |
| `n_train` | **2,099** |
| `n_val` | **450** |
| `n_test` | **451** |
| `n_features` | 22 |
| `seed` | 42 |

`2,099 + 450 + 451 = 3,000`. Independent corroboration:
`backend/data/models/data_leakage_audit_phase_b.json` records `n_total: 3000`, `n_train: 2099`;
`baseline_metrics_phase_b.json` records `train: 2099`; the per-model `n_samples` fields in
`evaluation_results.json` are 2099 / 450 / 451.

`SyntheticDataGenerator(seed=42).generate_dataset(n_samples=3000)` reproduces these counts exactly.

### 1.2 Where `3,601` and `2,700` come from

`3,601 = 2,700 + 450 + 451`, and `2,700 = 75% × 3,600`. The claim therefore describes a
**3,600-record** run split 75 / 12.5 / 12.5 — a partition shape that matches no artifact in the
repository:

- no artifact contains 3,600 or 3,601 records;
- no script calls `generate_dataset(n_samples=3600)` (the training entry points use 3000);
- no manifest, log or evaluation file names that run.

**Classification: unresolved due to missing historical evidence.** The figure is a documentation
artefact of an earlier revision; its origin cannot be recovered from the tree. It has been corrected
to the artifact values in every current document and is marked unreconciled rather than explained away.

### 1.3 Documents corrected in U8.5

| Document | Before | After |
|:--|:--|:--|
| `AQUAMEDI_AI_MODEL_CARD.md` | 3,601 / 2,700 | 3,000 / 2,099 (correction note retained) |
| `AQUAMEDI_AI_VIVA_QUESTIONS.md` | 3,601 / 2,700 | 3,000 / 2,099 |
| `AQUAMEDI_AI_SEMINAR_SPEAKER_NOTES.md` | 3,601 / 2,700 | 3,000 / 2,099 |
| `AQUAMEDI_AI_PROJECT_REPORT.md` | 2,700 | 2,099 |
| `AQUAMEDI_AI_FINAL_ML_MODEL_INTEGRITY_REPORT.md` | 3601 / 2700 | 3000 / 2099 |
| `scripts/generate_seminar_presentation.py` | 3,601 records | 3,000 records |

## 2. Artifact inventory and integrity

All protected artifacts were byte-identical at the start and end of this phase.

| Artifact | SHA-256 | Bytes |
|:--|:--|--:|
| `backend/data/models/evaluation_results.json` | `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d` | 4,104 (CRLF worktree) |
| `backend/data/models/xgb_model.joblib` | `0b320f0730fa4c57863a4435c40139fa433cd248cd2991f915a5a657efd97d56` | — |
| `backend/data/models/rf_model.joblib` | `84d37e0d80cf37aa058acaec4fef850c90a10f6c80000d260bebc14dadd11d75` | — |
| `backend/data/models/encoders.joblib` | `bdaa3f8e9332242e49d5feee737ada7d908ef89f8adcadce5d5cbaf1b9fa32dd` | — |

`git status --porcelain -- backend/data` is **empty**, and `git diff --stat -- backend/data` is
**empty**: all 60 tracked files under `backend/data` are identical to HEAD.

The model was **read** during this phase (`joblib.load`) to establish its hyperparameters,
`n_features_in_` and `best_iteration`. No write, save, re-fit or replacement occurred.

## 3. The three hash domains

The recurring confusion around `evaluation_results.json` is caused by three genuinely different
objects. They are not competing measurements of one thing.

| Domain | How it is computed | Value |
|:--|:--|:--|
| **Working-tree file** | raw bytes on disk, CRLF line endings | `a4285bc8…a4d`, 4,104 bytes |
| **Normalised text** | same content with CRLF → LF | `53f21d99…`, 3,948 bytes |
| **Git blob** | SHA-1 over the blob object git actually stores | `d2b5102a…` |

The 4,104 − 3,948 = **156 byte** difference is exactly 156 CR bytes, i.e. the file has 156 lines and
the worktree uses CRLF while the blob is stored with LF.

A prior revision (`8e7cf9c`, "honesty fixes") produced a fourth state: blob SHA-1 `5dadbe5a…`, size
3,850, LF digest `36ecdce1…`, CRLF digest `9d74a054…`. That commit both appended the `conformal` block
and touched `conformal_predictor.py` by +36 lines.

### 3.1 The unresolved digest

The historical digest `85C1972F…` quoted in U8.3 **cannot be reproduced from any revision**. U8.3
attributed it to "the `560ab24` blob", but `560ab24` is a **commit** id, not a blob id — the
attribution is a category error, not a hash mismatch.

**Classification: unresolved.** Recorded as such; not used as evidence anywhere in U8.5.

## 4. Why the conformal block has no run linkage

The `conformal` block in `evaluation_results.json` contains exactly three keys:

```json
"conformal": { "q_hat_m3": 45.68, "q_norm_m3": 25.661, "confidence_level": 0.9 }
```

There is no training-run id, timestamp, model hash, or residual digest. Consequently:

- threshold ↔ model pairing is **numerically** proven (`q_norm` matches XGBoost, not RandomForest),
- but it is **not documentarily** proven — no record ties the block to a specific run.

A grep across the repository confirms that **no script writes `q_hat_m3` or `q_norm_m3`**; the block
was appended by hand in commit `8e7cf9c`. That is the mechanism by which the `44.68 → 45.68` digit
error entered, and the reason the exact authoring step is unrecoverable.

**Forward requirement:** the training pipeline should emit the `conformal` block itself, including
`alpha`, `n_cal`, `k`, the quantile method, the residual-array digest, the model digest and a run id.
That is a code change to an artifact-producing path and is out of scope here.

## 5. Related engineering debt

| Item | Status |
|:--|:--|
| `evaluation_results.json` is CRLF in the worktree, LF in git | **open** — a repository-wide `.gitattributes` policy would fix it; not applied |
| Partial mitigation already present | `compute_file_sha256()` normalises LF → CRLF for evaluation JSON so CI and local agree |
| `conformal` block has no writer script | **open** — see §4 |
| `best_model` is computed but not used by serving | **documented** — see `MODEL_SELECTION_AND_SERVING_PROVENANCE.md` |
| `candidate_v3_xgboost.json` named in earlier mandates but absent | **open, unrelated** to conformal |

## 6. Non-claims

- No artifact was regenerated, corrected or replaced.
- The `3,601` origin is not invented or explained away.
- The `85C1972F…` digest is not attributed to any revision.
