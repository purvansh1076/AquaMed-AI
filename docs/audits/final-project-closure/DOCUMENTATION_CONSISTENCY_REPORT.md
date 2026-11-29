# Documentation Consistency Report

**Scope:** current project-facing documents (the college PowerPoint and its binary copies are excluded and were not
modified).

---

## 1. Canonical facts used for cross-checking

| Topic | Canonical statement |
|---|---|
| Model | 22 engineered features; XGBoost `n_estimators=300`, `max_depth=6`, `learning_rate=0.05`, `subsample/colsample_bytree=0.8`, `reg_alpha=0.1`, `reg_lambda=1.0`, `best_iteration=120` |
| Selection vs serving | RandomForest selected by the trainer's test-MAE rule; XGBoost served at runtime |
| Dataset | 3,000 = 2,099 train + 450 validation/calibration + 451 test |
| Unreconciled history | `3,601 / 2,700` matches no artifact; marked unreconciled wherever mentioned |
| Calibration | 450 validation records used for early stopping **and** residuals; empirical only |
| Area scaling | `s(A)` is outside the strict split-conformal construction |
| Absolute threshold | stored `45.68`; exact 44.583988; interpolated 44.676646; provenance unresolved |
| Coverage | 407/451 = 90.24% unscaled; 439/451 = 97.34% area-scaled |
| Guarantee | `guarantee_status = heuristic_area_scaled_no_finite_sample_guarantee` on the served path |

---

## 2. Document-by-document result

| Document | Model | Dataset | Calibration | Coverage | Verdict |
|---|---|---|---|---|---|
| `README.md` | ✅ 22 features, empirical intervals | ✅ | ✅ no guarantee | ✅ | Consistent |
| `RELEASE_NOTES.md` | ✅ 300/6/0.05, best_iteration 120 | ✅ 2,099/450/451 | ✅ empirical | ✅ 90.24 / 97.34 | Consistent |
| `docs/AQUAMEDI_AI_MODEL_CARD.md` | ✅ full 22-column table, artifact hyperparameters | ✅ 3,000 + correction note | ✅ no guarantee, exposure stated | ✅ 407/439 | Consistent |
| `docs/AQUAMEDI_AI_PROJECT_REPORT.md` | ✅ | ✅ | ✅ exact/interp/stored | ✅ 407/439, 406 | Consistent |
| `docs/AQUAMEDI_AI_VIVA_QUESTIONS.md` | ✅ | ✅ 3,000 + note | ✅ four-partition answer | ✅ | Consistent |
| `docs/AQUAMEDI_AI_SEMINAR_SPEAKER_NOTES.md` | ✅ | ✅ 3,000 | ✅ measurements not guarantees | ✅ 407/439 | Consistent |
| `docs/AQUAMEDI_AI_AI_ML_VALIDATION.md` | ✅ | ✅ | ✅ heuristic status | ✅ | Consistent |
| `docs/AQUAMEDI_AI_API_REFERENCE.md` | ✅ | — | ✅ exposure example | — | Consistent |
| `docs/AQUAMEDI_AI_MASTER_ARCHITECTURE.md` | ✅ | — | ✅ uncertainty-layer caveat | — | Consistent |
| `docs/AQUAMEDI_AI_SYSTEM_ARCHITECTURE.md` | ✅ | ✅ | ✅ | ✅ | Consistent |
| `docs/AQUAMEDI_AI_IMPLEMENTATION_REPORT.md` | ✅ | ✅ | ✅ | ✅ | Consistent |
| `docs/AQUAMEDI_AI_FEATURE_MATRIX.md` | ✅ implemented vs planned | — | — | — | Consistent |
| `docs/AQUAMEDI_AI_FINAL_READINESS_REPORT.md` | ✅ | ✅ | ✅ | ✅ 90.24/97.34, no guarantee | Consistent |
| `docs/AQUAMEDI_AI_FINAL_ACCEPTANCE_REPORT.md` | ✅ 22 features | ✅ | ✅ | ✅ | Consistent |
| `docs/AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md` | ✅ | ✅ banner note | ✅ banner note | ✅ | Consistent (historical body + supersession banner) |
| `docs/AQUAMEDI_AI_FINAL_ML_CONSISTENCY_AUDIT.md` | ✅ | ✅ banner note | ✅ | ✅ | Consistent |
| `docs/AQUAMEDI_AI_FINAL_ML_MODEL_INTEGRITY_REPORT.md` | ✅ | ✅ banner note | ✅ | ✅ | Consistent |
| `docs/AQUAMEDI_AI_FINAL_QA_REPORT.md` | ✅ | ✅ | ✅ | ✅ | Consistent |
| `docs/PR_DESCRIPTION.md` | ✅ | ✅ | ✅ | ✅ | Consistent |
| `docs/AQUAMEDI_AI_RELEASE_NOTES_V1.0.md` | ✅ | ✅ | ✅ | ✅ | Consistent |

Older project-level audit reports received a supersession banner plus inline numeric corrections in U8.4/U8.5, so
their historical verdicts are preserved while the numbers agree with the artifacts.

---

## 3. Historical records preserved

`docs/audits/phase-u8-1-…` through `phase-u8-5-…` and everything under `docs/archive/**` are treated as historical
records and were **not** rewritten. Their superseded claims (e.g. "distribution-free finite-sample guarantee",
3,601 records, 90.47%) remain visible in their own context and are contradicted by later phases by design — that is
the audit trail. Current project-facing documents are the ones that must agree, and they do.

---

## 4. Feature descriptions vs implementation

No current document claims autonomous real-world water release, live actuator control, or production deployment.
Where real-world operation is discussed, it is framed as requiring hydrodynamic modelling, SCADA actuators, flow
meters and a supervised pilot (`AQUAMEDI_AI_INDEPENDENT_FINAL_ENGINEERING_AUDIT.md`,
`docs/UNSLOP_FINAL_AUDIT_REPORT.md`, viva Q1.10).

The phrase "production-ready modules" in `AQUAMEDI_AI_IMPLEMENTATION_REPORT.md` refers to engineering hardening of
code modules (security, database, spatial, multilingual), not to operational deployment; the document does not
claim a live deployment.

---

## 5. Non-authoritative files

`docs/**/*.bak`, `*.pre_citation.bak`, `*.claim_audit.bak`, `*.submission_correction.bak` and `README.md.bak` are
snapshot copies from earlier phases. They are not linked from the current docs and must not be read as current.
They were left untouched (deleting them would be an unrequested change to preserved work).

---

## 6. PowerPoint boundary

The college-prescribed deck (`../AquaMediAI_Technical_Seminar.pptx` in the workspace root) and the in-repo copy
`docs/AQUAMEDI_AI_TECHNICAL_SEMINAR.pptx` were not opened, regenerated, restyled or audited. The generator script
`scripts/generate_seminar_presentation.py` holds corrected text, but the binary deck was deliberately **not**
rebuilt from it.

---

## 7. Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| D-01 | — | All current documents agree on model, dataset, calibration, coverage | Verified |
| D-02 | — | `3,601 / 2,700` appears only with an explicit unreconciled marker | Verified |
| D-03 | — | No current document asserts a finite-sample guarantee | Verified |
| D-04 | Info | `.bak` snapshots contain stale numbers | Non-authoritative; documented here |
| D-05 | Info | Historical audits retain superseded claims | Intended audit trail |

No documentation edit was required in this closure review.
