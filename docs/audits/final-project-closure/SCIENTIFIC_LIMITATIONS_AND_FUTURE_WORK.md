# Scientific Limitations and Future Work

**Purpose:** state plainly what this project has and has not established, without overstating the limits or
undervaluing the engineering.

---

## 1. What the project genuinely demonstrates

* A complete, tested decision-support pipeline: synthetic FAO-56 data generation → 22-feature engineering →
  XGBoost/RandomForest training → empirical interval estimation → OR-Tools GLOP allocation → fairness metrics →
  multi-agent negotiation → conflict detection → role-separated React portals.
* Reproducible metrics on a fixed seeded split (test MAE 18.63 m³ for XGBoost; 17.49 m³ for RandomForest).
* A disclosed, metadata-carrying uncertainty layer rather than a point estimate presented as certainty.
* Server-enforced RBAC, PBKDF2 password storage, rate limiting, and no embedded secrets.

These are real engineering achievements and are unaffected by the limitations below.

---

## 2. Limitations

### L1 — Synthetic data only

All 3,000 records come from `SyntheticDataGenerator(seed=42)`, calibrated on FAO-56 Penman-Monteith with
parameterised regional distributions and 10% Gaussian noise. No record is an in-situ field measurement. The model
learns the simulator's physics and noise model, so its accuracy is evidence of pipeline correctness, not of
agronomic predictive skill in a real district.

### L2 — No independent regional ground truth

No IMD station series, CWC release record, or Water Users Association delivery log was used. There is therefore no
external validation of ET0, Kc, or delivered volume against observed regional data.

### L3 — Calibration is model-selection exposed

The 450-record calibration partition is the validation split used for early stopping (`best_iteration = 120`). The
residuals that set the quantile are therefore not exchangeable with the served model's future errors. The API
reports this as `calibration_selection_exposure = val_split_used_for_model_selection`.

### L4 — Area scaling sits outside the strict construction

`q̂ · s(A)` is a heteroscedastic heuristic layered on a split-conformal threshold. It is conservative in
measurement (97.34% vs 90.24%) but carries no finite-sample guarantee, and the reported status says so.

### L5 — No formal guarantee is claimed

`guarantee_status = heuristic_area_scaled_no_finite_sample_guarantee` on the served path. The 90% figure is a
nominal target, not a coverage probability for an individual prediction.

### L6 — Absolute threshold provenance unresolved

`q_hat_m3 = 45.68` is established only as a leading-digit transcription of the reproduced `44.68`
(`44.676646`). The exact authoring moment is unobservable and no script in the repository writes that key. The
historical `45.6798` is not reproducible by any variant.

### L7 — Trainer selection disagrees with the served model

The trainer's test-MAE rule selects RandomForest; the runtime serves XGBoost. Intervals are XGBoost-calibrated
(`q_norm` reproduces to 2.7 × 10⁻⁵; RandomForest would be 25.306). Mixing them would be invalid, so the served model
is left unchanged and the discrepancy is documented.

### L8 — Negotiation and digital twins are simulations

Concessions, BATNA utilities and agreement outcomes are computed from configured utility functions over simulated
farmers. No real farmer negotiation, behavioural study or field trial underpins the parameters.

### L9 — Fairness is evaluated on simulated populations

Jain, Nash and MaxMin values are correct implementations, but the populations are generated, so the measured
fairness says nothing about equity in an actual canal command area.

### L10 — No pilot, no actuation

There is no supervised farmer pilot, no operational monitoring, and no actuator or SCADA integration. The system
recommends; it does not release water.

### L11 — RandomForest served-model recalibration absent

If the selection rule were honoured, RandomForest intervals would need their own thresholds. That work was not
done because switching the served model is out of scope.

---

## 3. Future work plan

Each step has an acceptance criterion so it can be verified rather than asserted.

| # | Step | Acceptance criterion |
|---|---|---|
| 1 | **Four-way partitioning.** Split into train / model-selection / untouched calibration / independent test (e.g. 60/15/15/10) with a fixed seed and recorded indices. | Partition sizes and indices recorded in a manifest; no overlap asserted by a test |
| 2 | **Untouched calibration set.** Early stopping and hyper-parameter choice use only the model-selection split; calibration records are never passed to `eval_set`. | Code test asserts `eval_set` ≠ calibration indices |
| 3 | **Retrain and regenerate.** Retrain XGBoost (and RandomForest for comparison), emit `conformal` from the pipeline rather than hand-appending it, and write the exact order statistic. | `evaluation_results.json` produced by one script; `q_hat_m3` equals the emitted order statistic to 1e-6 |
| 4 | **Independent test evaluation.** Measure coverage on the untouched test split only; report point estimate, interval, and per-crop breakdown. | Coverage and n reported per crop; no reuse of calibration records |
| 5 | **Regional ET0 / crop-water validation.** Obtain IMD or CWC station data and district crop-water requirements; compare predicted demand against observed deliveries for at least one full season. | Documented MAE/bias against observed values, with the data source and period cited |
| 6 | **Fairness with real regional data.** Re-run the allocator on real farmer holdings and canal capacities; report distributional outcomes and minimum-requirement violations. | Fairness report over real holdings, with violations counted |
| 7 | **Supervised farmer pilot.** Small, consented pilot with an agronomist in the loop; recommendations only, human approval before any release. | Pilot protocol, consent record, and pre-registered success criteria |
| 8 | **Operational monitoring and human oversight.** Log every recommendation, track realised vs recommended volume, alert on drift, and keep a human approval gate for any actuation. | Monitoring dashboard + drift alarm + documented approval workflow |

Only after steps 1–4 may a finite-sample coverage claim be made; only after 5–6 may regional predictive validity be
claimed; only after 7–8 may operational readiness be discussed.

---

## 4. Wording that must be avoided

* "Guaranteed 90% coverage" — false for the current construction.
* "Validated on regional data" — no regional ground truth exists yet.
* "Deployed water management system" — there is no deployment, pilot or actuation.
* "The best model is served" — the selection rule chose RandomForest; XGBoost is served for calibration pairing.
* "3,601 records" — matches no artifact.

The current documentation avoids all five.
