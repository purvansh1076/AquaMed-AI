# Dataset Count Reconciliation (F7)

**Reported counts:** 3,601 · 3,000 · 2,099 (plus 2,700 and 976 in various documents).
**Finding:** the artifact-authoritative split is **3,000 = 2,099 + 450 + 451**. The 3,601 / 2,700 figures
are not backed by any artifact and are marked **unreconciled**.

---

## 1. Confirmed facts — what the artifacts say

`backend/data/models/evaluation_results.json` (SHA-256 `a4285bc8…`, unmodified):

```json
"dataset": { "n_total": 3000, "n_train": 2099, "n_val": 450, "n_test": 451,
             "n_features": 22, "seed": 42, ... },
"XGBoost":   { "test_metrics": { "n_samples": 451 } },
"RandomForest": { "test_metrics": { "n_samples": 451 } }
```

Reproduced independently in this phase by
`SyntheticDataGenerator(seed=42).generate_dataset(n_samples=3000)` + `train_val_test_split(df, seed=42)`:

| Partition | Artifact | Reproduced | Share |
|:--|--:|--:|--:|
| total | 3,000 | 3,000 | 100% |
| train | 2,099 | 2,099 | 69.97% |
| val (calibration) | 450 | 450 | 15.00% |
| test | 451 | 451 | 15.03% |

`n_train = 2,099` rather than 2,100 because the split is a two-stage `train_test_split` on 3,000 rows
(70/30, then 50/50 on the remainder), which routes the odd row to the test partition.

## 2. Where 3,601 comes from

`3,601 = 2,700 + 450 + 451`, and `2,700 = 75% × 3,600`. The claim therefore describes a **3,600-record**
dataset split 75 / 12.5 / 12.5 — a different generator configuration from the shipped run.

Documents that assert it:

| Document | Line |
|:--|:--|
| `docs/AQUAMEDI_AI_MODEL_CARD.md` (§5) | "Total Dataset Size: N = 3,601", "Training Partition: N = 2,700" |
| `docs/AQUAMEDI_AI_SEMINAR_SPEAKER_NOTES.md` | "3,601 records … 2,700 samples (75%)" |
| `scripts/generate_seminar_presentation.py` | "Master Dataset: N = 3,601 records" |
| `docs/AQUAMEDI_AI_VIVA_QUESTIONS.md` | "dataset (N=3,601) … Training (N=2,700)" |
| `docs/AQUAMEDI_AI_FINAL_ML_MODEL_INTEGRITY_REPORT.md` | "master dataset (N=3601)" |

## 3. Why it cannot be reconciled

Exhaustive check of every persisted dataset artifact:

| Artifact | Records |
|:--|--:|
| `evaluation_results.json` → `dataset.n_total` | **3,000** |
| `candidate_v1/split_metadata.json` → `total_records` | 976 |
| `candidate_v2/split_metadata.json` | 2,928 train / 978 val / 976 test (annual weather split) |
| `candidate_v3/split_metadata.json` → `test_samples` | 976 |

No artifact contains 3,600 or 3,601 records, and no script in the repository generates `n_samples=3600`
(the training entry points use 3000). There is no derivation, log, or manifest that produces 3,601.

**Status: unresolved.** The most likely explanation is an earlier 3,600-record generator run whose output
was never persisted (the numbers are internally consistent for a 75/12.5/12.5 split of 3,600, with
rounding of 450/450 → 450/451). It is recorded as an unverified historical claim, not as fact.

## 4. What was corrected

`docs/AQUAMEDI_AI_MODEL_CARD.md` §5 now states:

- Total: **3,000** records, sourced to `dataset.n_total` and reproduced by the seeded generator.
- Partitions: **2,099 / 450 / 451**, with percentages 69.97 / 15.00 / 15.03.
- An explicit correction note recording that the earlier `3,601 / 2,700` figures match no artifact and are
  unresolved.
- The leakage sentence now refers to encoders fitted on the **2,099** training records.
- A new bullet states that partition independence is **not** satisfied for XGBoost calibration, because
  `n_val` also performed early stopping (F1).

The other documents listed in §2 were **not** rewritten in this phase (they are narrative/seminar
material); they are enumerated in `REMAINING_LIMITATIONS.md` as outstanding text corrections.

## 5. What the correction does and does not change

| Aspect | Effect |
|:--|:--|
| Served predictions | none — the model and threshold are untouched |
| Conformal calibration size (450) | unchanged; 450 is correct in both the old and corrected descriptions |
| Reported test metrics (N=451) | unchanged and already correct |
| Claimed training-set size | corrected from 2,700 to the artifact's 2,099 |
| Claimed total | corrected from 3,601 to the artifact's 3,000 |

## 6. Remaining uncertainty

| Item | Status |
|:--|:--|
| Origin of the 3,601 figure | **unresolved** — no artifact, log or manifest supports it |
| Whether a 3,600-record run ever existed | **unknown** — plausible, not evidenced |
| Whether shipped models were trained on 2,099 or on some other count | **verified as 2,099** via `train_metrics.n_samples` and exact metric reproduction |
