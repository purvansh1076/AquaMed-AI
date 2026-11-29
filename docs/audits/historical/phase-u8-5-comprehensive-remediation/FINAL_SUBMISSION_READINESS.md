# Final Submission Readiness

The mandate asks for five **separate** judgements. They are answered one at a time, with the evidence
for each, and they are not collapsed into a single verdict.

---

## Criterion 1 — Software-tested

**Verdict: YES.**

| Check | Result | Exit |
|:--|:--|:--:|
| Backend suite (`pytest -q`) | 1008 passed, 0 failed, 5 pre-existing warnings, 56.78 s | 0 |
| Frontend suite (`npx vitest run`) | 118 passed / 13 files, 71.50 s | 0 |
| TypeScript (`npx tsc -b`) | no errors | 0 |
| Production build (`npm run build`) | built in 998 ms | 0 |
| Lint (`npx oxlint`) | 0 errors, 14 pre-existing warnings | 0 |

Coverage includes the API contract (real serialized HTTP responses), the statistics (guarantee-status
lattice, order statistics, area scaling), the frontend rendering, RBAC, strict JSON, and backward
compatibility of response keys.

**Limits of this evidence.** Tests prove the software behaves as specified against synthetic data in a
local test client. They do not prove behaviour in a deployed environment, and no browser-interaction or
end-to-end deployment test was run.

---

## Criterion 2 — Statistically honest

**Verdict: YES.**

The claim surface has exactly one source of truth (`guarantee_status`), and every layer now agrees
with it:

| Layer | What it says |
|:--|:--|
| Served API | `heuristic_area_scaled_no_finite_sample_guarantee` |
| Normalised artifact path | `empirical_calibration_model_selection_exposed` |
| Caller arrays, no attestation | `empirical_calibration_provenance_unverified` |
| Caller arrays, attested | `nominal_exchangeability_assumed` |
| Unknown sample size | `unverified` |
| No usable calibration | `unavailable` + null bounds |
| `method` string | construction only, no guarantee vocabulary |
| Frontend note | caveat appended for every empirical/heuristic status |
| Model card, reports, viva, slides | empirical calibration, no formal guarantee |

The specific honesty corrections:

- "Never fitted on" / "untouched validation split" wording is gone; the module documents that the same
  450 records selected the model (`best_iteration = 120`, `best_score` = recorded val RMSE) **and**
  produced the quantile.
- The four-partition design that would justify a guarantee is documented in code and in the audit set.
- The `45.68` digit error is disclosed rather than hidden, and marked as retained, not repaired.
- `45.6798` and `90.47%` are marked **unresolved**, not silently deleted or explained away.

**What is not claimed:** a distribution-free finite-sample guarantee, a certified per-prediction 90%
probability, conditional coverage, or a repaired calibration set.

---

## Criterion 3 — Academically submission-ready

**Verdict: YES, for a viva on this work as it stands.**

The materials now support the questions an examiner will actually ask:

| Likely question | Answer now in the materials |
|:--|:--|
| "What does conformal prediction guarantee?" | The theory is stated correctly (Q3.1), *and* the paragraph immediately following explains why the deployed pipeline does not meet its premises |
| "Was your calibration set independent?" | No — it was the early-stopping split; `best_iteration = 120` and the score match are given as evidence |
| "Then what does 90% mean?" | A nominal target, measured empirically: 90.24% unscaled, 97.34% area-scaled |
| "Why is `q̂` = 45.68 when the exact statistic is 44.58?" | A leading-digit transcription error of 44.68, proven via the sibling `q_norm` match, retained as the conservative direction because artifacts are frozen |
| "Why does the artifact say `best_model = RandomForest` if you serve XGBoost?" | The trainer's rule (lowest test MAE) correctly picks RandomForest; serving XGBoost is a size/latency decision that is now documented |
| "Is your dataset 3,601 records?" | No — 3,000 (2,099 / 450 / 451); `3,601` is unreconciled and matches no artifact |
| "What would make the guarantee real?" | Four disjoint partitions and a normalised calibration score, spelled out |

Achievements preserved and still stated: a working multi-tier platform, a 22-feature XGBoost surrogate
at `R² = 0.9699` / MAE 18.631 m³, OR-Tools allocation, Nash-bargaining mediation, SHA-256 Merkle audit
certificates, 1008 + 118 passing tests, and byte-identical model artifacts.

**One outstanding item:** `docs/AQUAMEDI_AI_TECHNICAL_SEMINAR.pptx` is a binary deck built from the old
text. The generator is corrected; the deck must be **regenerated and visually reviewed** before it is
presented. This was not done here — regenerating and inspecting a slide deck was not part of the
requested verification, and a deck that has not been looked at must not be described as correct.

---

## Criterion 4 — Scientifically validated on independent regional data

**Verdict: NO.**

| Requirement | Status |
|:--|:--|
| Real field records | **None.** All data from `SyntheticDataGenerator(seed=42)` |
| Independent regional ground truth | **None.** No Ahmednagar farmer/parcel records |
| IMD / CWC ET₀ calibration | **Not performed** |
| External validation split | **None** |
| Physical telemetry | **None** |

Every reported metric — `R² = 0.9699`, MAE 18.631 m³, 90.24% / 97.34% coverage — is a measurement on
synthetic data generated from FAO-56 equations with Gaussian noise. It demonstrates that the pipeline
learns and calibrates correctly against a known ground truth. It is **not** evidence of field accuracy
or of generalisation to a real canal command area.

This is stated explicitly in the model card, `KNOWN_LIMITATIONS.md`, and every report corrected in this
phase.

---

## Criterion 5 — Ready for a supervised field pilot

**Verdict: NOT YET.**

A supervised pilot is technically feasible with the current build, but three prerequisites are unmet:

| Prerequisite | Status | Blocking? |
|:--|:--|:--|
| Disjoint calibration split so the interval is genuinely calibrated | **Missing** (requires retraining) | Yes, for any use of the interval as a risk bound |
| Regional ground-truth data for ET₀ and demand | **Missing** (requires collection) | Yes, for agronomic validity |
| Approved data-collection protocol and human-in-the-loop sign-off | **Documented**, not executed | Yes, procedural |

What *is* ready: the software runs, the safety boundaries are documented
(`docs/KNOWN_LIMITATIONS.md`, `docs/phase-g/`), RBAC is enforced, artifacts are frozen and hashed, and
the system never presents its interval as a certified bound — which is precisely the property a pilot
needs while calibration is still being established.

---

## Summary

| # | Criterion | Verdict |
|:--:|:--|:--|
| 1 | Software-tested | **YES** |
| 2 | Statistically honest | **YES** |
| 3 | Academically submission-ready | **YES** (regenerate the `.pptx`) |
| 4 | Scientifically validated on independent regional data | **NO** |
| 5 | Ready for a supervised field pilot | **NOT YET** |

These are deliberately different answers. A submission-ready, honestly-documented, well-tested system
that has not been validated on field data is exactly what this project is — and saying so is the point
of the last three phases.
