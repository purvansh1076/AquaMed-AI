# Academic Documentation Audit

**Question:** after this phase, does every document a viva examiner might open describe the
implementation honestly, in language a third-year B.Tech CSE student can defend?

---

## 1. Policy applied

| Category | Treatment |
|:--|:--|
| **Current submission materials** (reports, model card, viva, speaker notes, architecture, release notes, API reference, slide generator) | Corrected in place |
| **Earlier project-level audit reports** (integrity, consistency, QA, acceptance, readiness, independent engineering audit) | Supersession banner prepended **and** stale figures corrected inline |
| **Historical U8.1–U8.4 audit directories** | **Left byte-identical** as the historical record; supersession noted in U8.5 |
| **Archived material** (`docs/archive/**`) | Untouched |

Reason for the split: a U8.1–U8.4 report is a dated finding about what was true then — rewriting it
would destroy the audit trail. A project report or viva answer is read as *the current position* —
leaving it stale would misinform the examiner.

## 2. What every corrected document now says

Consistent across all of them:

1. **What conformal prediction does** — it converts a point prediction into an interval using a
   quantile of held-out residuals, targeting a nominal `1 − α` coverage level.
2. **How this interval is constructed** — an absolute-residual threshold `q̂` from the 450-record
   validation split, multiplied by `s(A) = 0.8 + 0.2·clip(A, 0.5, 5.0)`, lower bound clamped at 0.
3. **Why early stopping matters** — `eval_set=[(X_val, y_val)]` with `early_stopping_rounds=20`
   retained `best_iteration = 120`, so the same 450 records chose the model *and* produced the
   residual quantile. They are selection-contaminated and not exchangeable with future errors.
4. **Why coverage is empirical, not guaranteed** — because of (3), plus the area scaling applied after
   calibration, the 90% level is a target that was *measured*, not a bound that is *certified*.
5. **Why RandomForest and XGBoost have different roles** — the trainer picks the lowest test MAE
   (RandomForest, 17.486 vs 18.631), but production serves XGBoost for artifact size and latency; the
   conformal thresholds belong to XGBoost and do not transfer.
6. **Why the stored threshold is a provenance limitation** — `45.68` is `44.68` mis-recorded; the
   exact statistic is `44.583988` and the interpolated value `44.676646`. It is retained because
   artifacts are frozen and the error is conservative.
7. **What a future independent calibration split requires** — four disjoint partitions: training,
   model-selection/early-stopping, untouched calibration, independent final test.

## 3. Files corrected

Nineteen files were newly modified by U8.5 (18 Markdown + 1 Python), plus further edits to the model
card, which U8.4 had already modified.

| # | File | Correction |
|:--:|:--|:--|
| 1 | `RELEASE_NOTES.md` | distribution-free → empirical; coverage 90.24% / 97.34%; group component scoped |
| 2 | `docs/AQUAMEDI_AI_AI_ML_VALIDATION.md` | §3 rewritten (stale `q̂ = 1.84`, removal of non-existent survival clamping) |
| 3 | `docs/AQUAMEDI_AI_API_REFERENCE.md` | conformal block: real key names + `guarantee_status` + exposure; note added |
| 4 | `docs/AQUAMEDI_AI_FEATURE_MATRIX.md` | "90% confidence interval" → nominal target, no guarantee |
| 5 | `docs/AQUAMEDI_AI_FINAL_ACCEPTANCE_REPORT.md` | `[0.0, 2.76]` labelled as legacy pre-calibration value |
| 6 | `docs/AQUAMEDI_AI_FINAL_ML_CONSISTENCY_AUDIT.md` | banner; theory vs implementation separated; 408/451 → 407/451 |
| 7 | `docs/AQUAMEDI_AI_FINAL_ML_MODEL_INTEGRITY_REPORT.md` | banner; `45.6798` → exact 44.583988 / 44.676646; counts 3000/2099 |
| 8 | `docs/AQUAMEDI_AI_FINAL_QA_REPORT.md` | exchangeability caveat reframed |
| 9 | `docs/AQUAMEDI_AI_FINAL_READINESS_REPORT.md` | "guarantee 90% coverage" → empirical, no guarantee; coverage figures |
| 10 | `docs/AQUAMEDI_AI_IMPLEMENTATION_REPORT.md` | "distribution-free 90% confidence" → empirical target |
| 11 | `docs/AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md` | banner; "matching the theoretical guarantee" removed; 90.47% corrected |
| 12 | `docs/AQUAMEDI_AI_MASTER_ARCHITECTURE.md` | uncertainty layer description; diagram label |
| 13 | `docs/AQUAMEDI_AI_MODEL_CARD.md` | §1 22 features + 300/6/0.05; §3 full 22-column table; §4 measured coverage; limitations updated |
| 14 | `docs/AQUAMEDI_AI_PROJECT_REPORT.md` | §1, §3, §5, §8.1, §8.2, §10 table; 45.6798 → 44.58/44.68 with digit-error note; 2,700 → 2,099 |
| 15 | `docs/AQUAMEDI_AI_RELEASE_NOTES_V1.0.md` | calibrated-quantile bullet corrected |
| 16 | `docs/AQUAMEDI_AI_SEMINAR_SPEAKER_NOTES.md` | slides 3, 7, 8, 11, 12 narration rewritten; 3,601 → 3,000 |
| 17 | `docs/AQUAMEDI_AI_SYSTEM_ARCHITECTURE.md` | "distribution-free" removed |
| 18 | `docs/AQUAMEDI_AI_VIVA_QUESTIONS.md` | Q3.1 status paragraph, Q3.2, Q3.3, Q3.5, Q3.7 rewritten; §2 counts |
| 19 | `docs/PR_DESCRIPTION.md` | summary + group-conformal bullet |
| 20 | `scripts/generate_seminar_presentation.py` | slide 3, 7, 9, 11 wording; `3,601` → `3,000`; `45.6798` → reproduced values; 408/451 → 407 / 439 |

## 4. Banner text used on earlier audit reports

> **Supersession note (Phase U8.5).** This document is a historical engineering record. Its conformal
> statements are superseded by `docs/audits/phase-u8-5-comprehensive-remediation/`. In summary: the
> calibration split also performed XGBoost early stopping (`best_iteration = 120`), so the interval is
> **empirically calibrated** and carries no distribution-free finite-sample guarantee; reproduced
> held-out coverage is 90.24% unscaled and 97.34% area-scaled (the legacy 90.47% / 408-of-451 figure is
> not reproducible); and the dataset holds 3,000 records (2,099 / 450 / 451), not 3,601
> (2,700 / 450 / 451). Individual stale figures are corrected inline below.

Applied to: `AQUAMEDI_AI_FINAL_ML_MODEL_INTEGRITY_REPORT.md`,
`AQUAMEDI_AI_FINAL_ML_CONSISTENCY_AUDIT.md`, `AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md`.

## 5. Defensive strength preserved

The corrections remove unsupportable claims without shrinking the achievement. Still true and still
stated:

- a working end-to-end platform: React 19 frontend, FastAPI backend, 22-feature XGBoost surrogate,
  OR-Tools GLOP allocation, Nash-bargaining multi-agent mediation, SHA-256 Merkle audit certificate;
- strong synthetic-benchmark accuracy: `R² = 0.9699`, MAE `18.631 m³`, RMSE `29.266 m³` on 451
  held-out records;
- a correct finite-sample order-statistic implementation, including the boundary where
  `k > n` and no interval should be returned;
- explicit, machine-readable uncertainty metadata on every response;
- **1,008 backend tests** and **118 frontend tests** passing, with model artifacts provably unchanged.

The statistical claim is narrower; the engineering is not.

## 6. Remaining documentation items

| Item | Status |
|:--|:--|
| `docs/FINAL_PROJECT_REPORT.md` (1,362 lines) | contains no conformal claims (searched); not modified |
| `docs/API_DOCUMENTATION.md`, `docs/ML_EVALUATION.md`, `docs/PROJECT_HANDOVER.md` | contain no conformal guarantee claims (searched); not modified |
| `docs/ARCHITECTURE.md`, `docs/KNOWN_LIMITATIONS.md` | already accurate; `KNOWN_LIMITATIONS.md` states synthetic-only and no-pilot boundaries |
| `AQUAMEDI_AI_TECHNICAL_SEMINAR.pptx` (binary) | the generator is corrected; the checked-in deck is stale and must be regenerated **and visually reviewed** before use |
| `docs/archive/**` and U8.1–U8.4 audit reports | intentionally untouched |
