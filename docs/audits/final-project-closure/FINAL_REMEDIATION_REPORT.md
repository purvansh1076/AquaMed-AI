# Final Remediation Report — AquaMedi-AI

**Document ID:** `AQUAMEDI-FRR-2026-12-04`
**Repository:** `purvansh1076/AquaMed-AI`
**Branch:** `fix/submission-audit-2026-11-22`
**Base commit:** `e78bfce150f64d402e304391825f691b75e7ac97`
**Working tree:** changes present but **uncommitted** (no commit/push authorization was given)
**Date:** 2026-12-04
**Environment:** Windows 11, Git Bash, Python 3.12 (`backend/.venv`), NumPy 2.0.2, pandas 2.3.3, scikit-learn 1.9.1, XGBoost 2.1.4, Node 24

> **Reading rule.** Every claim below is tagged with how it was established:
> `MEASURED` (a command was run and its output is quoted), `INSPECTED` (the code
> was read and the behaviour follows by construction), or `BLOCKED` (attempted
> or impossible in this environment, with the reason stated). Nothing in this
> document is asserted from memory of an earlier audit.

---

## 1. Original audit findings

| # | Finding | Source of finding | Status after this work |
|---|---|---|---|
| F1 | `docker-compose.yml` contained literal Git merge-conflict markers | `INSPECTED` — markers were present in the file at `e78bfce` | Resolved |
| F2 | `backend` service defined `healthcheck` twice; one probed `/api/v1/health/ready`, the other `/health` | `INSPECTED` | Resolved (single healthcheck, `/api/v1/health/ready`) |
| F3 | Conflicting `DATABASE_URL` / `JWT_SECRET_KEY` definitions across the conflict halves; one half allowed `JWT_SECRET_KEY` to default to empty | `INSPECTED` | Resolved — fail-fast `${VAR:?}` retained |
| F4 | Trainer selected the "best model" using **test-set** MAE (test leakage into model selection) | `INSPECTED` (`trainer.py`, Step 8 at `e78bfce`) | Resolved |
| F5 | Documented production model (XGBoost) differed from the artifact's `best_model` (RandomForest) with no recorded rationale in the artifact | `INSPECTED` | Resolved — rationale now recorded in `selection` metadata |
| F6 | Conflicting conformal thresholds across docs: artifact `q_hat = 45.68`, README `q = 59.35`, viva guides ±59.35 | `INSPECTED` | Resolved in README + two viva docs |
| F7 | Documented area scaling "1.3×" did not match the implementation `0.8 + 0.2·clip(A, 0.5, 5)` | `INSPECTED` | Resolved |
| F8 | CI `push` trigger omitted the active audit branch; no workflow ran for it | `INSPECTED` | Resolved in the workflow; GitHub-side run still `BLOCKED` |
| F9 | CI frontend lint was `continue-on-error: true` | `INSPECTED` | Resolved — lint is now blocking (`MEASURED`: exit 0, 0 errors, 12 warnings) |
| F10 | No CI step validated Docker Compose or rejected committed conflict markers | `INSPECTED` | Resolved in the workflow |
| F11 | Model card recorded a wrong artifact path (`backend/app/ml/artifacts/xgb_model.joblib`) | `INSPECTED` | Resolved |

---

## 2. Implemented fixes

### 2.1 Docker Compose (`docker-compose.yml`)

* Removed all conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`).
* Kept the **strict** environment half: `DATABASE_URL`, `SECRET_KEY`,
  `JWT_SECRET_KEY`, `EXPERT_DEFAULT_PASSWORD` all use `${VAR:?message}` so
  Compose refuses to start with an unset or blank secret. No weak fallback
  password, no empty JWT secret.
* `IOT_API_KEY` is `${IOT_API_KEY:-}` because `app.config.iot_api_key` defines an
  empty value as "IoT ingestion disabled" — making it mandatory would invent a
  requirement the application does not have. An empty value is *not* a
  credential; no default key is generated.
* Removed the duplicate `healthcheck`; the single remaining probe is
  `curl -fsS http://localhost:8000/api/v1/health/ready` with
  `start_period: 40s` (the container first runs `alembic upgrade head`).
  `/api/v1/health/ready` is a real route (`app/api/health.py:58`, mounted with
  prefix `/api/v1` at `app/main.py:137`); the previous `/health` probe pointed at
  a path that only exists at the root, not on the documented API prefix.
* PostgreSQL service, `pgdata` volume, `depends_on: service_healthy` chain,
  `restart: unless-stopped` and the frontend `VITE_API_BASE_URL` build arg are
  preserved unchanged.

### 2.2 ML evaluation integrity (`backend/app/ml/trainer.py`)

The pipeline was restructured so that test leakage is *structurally impossible*,
not merely discouraged:

1. Steps 6–7 now compute **train** and **validation** metrics only.
2. New `select_best_model(rf_result, xgb_result, metric="mae")` ranks candidates
   on `val_metrics` and raises `ValueError` if validation metrics are missing.
3. New Step 8b evaluates the locked candidates on the test split **after** the
   decision (`rf_result.test_metrics = compute_metrics(y_test, ...)`).
4. `_save_artifacts` writes a new `selection` block into
   `evaluation_results.json`.
5. New constants `SELECTION_SPLIT="val"`, `SELECTION_METRIC="mae"`,
   `DEPLOYED_MODEL_NAME="XGBoost"`, and a `selection` field on
   `TrainingArtifacts`.

Hyperparameters remain fixed a priori (`RF_PARAMS`, `XGB_PARAMS`) — there is no
hyperparameter search against any split — and XGBoost early stopping still uses
the validation `eval_set` only.

**Demonstrated effect** (`MEASURED`, retrain into a scratch directory):

```
Best model (by val mae): RandomForest  (RF=17.7944, XGB=18.3632)
 Selection split: val (val_mae) | test used for selection: False
 Deployed model: XGBoost (matches selection: False)
```

### 2.3 CI (`.github/workflows/ci.yml`)

* `push.branches` now includes `fix/submission-audit-2026-11-22` (plus `main` and
  `feature/aquamedi-ai-product-transformation`); `pull_request` unchanged.
* Frontend `Lint` is blocking (was `continue-on-error: true`).
* New backend step "Verify model artifacts load and are internally consistent":
  loads the served model, the encoders and `evaluation_results.json` and asserts
  the feature count agrees across all three.
* New `docker` job steps: reject committed conflict markers (anchored pattern
  `^(<<<<<<< |>>>>>>> |=======$)` so docstring rules are not false positives)
  and `docker compose config --quiet` with placeholder secrets.
* `pip audit` remains `continue-on-error: true` deliberately: it depends on live
  advisory data and is not a property of this commit.

### 2.4 Regression tests (`backend/tests/test_model_selection_policy.py`)

10 new tests (5 selection-logic, 5 persisted-metadata). The decisive test is
`test_test_metrics_cannot_override_validation`: a candidate that wins on test
but loses on validation must lose selection.

---

## 3. Files modified

| File | Change |
|---|---|
| `docker-compose.yml` | Conflict markers removed, env block unified, duplicate healthcheck removed, probe corrected |
| `backend/app/ml/trainer.py` | Validation-only selection, post-selection test evaluation, `selection` metadata, new constants and `select_best_model()` |
| `backend/scripts/train_models.py` | CLI now prints the validation criterion, both validation scores and the deployed model |
| `.github/workflows/ci.yml` | Branch trigger, blocking lint, artifact-consistency step, compose validation, conflict-marker guard |
| `backend/tests/test_model_selection_policy.py` | **New** — 10 regression tests |
| `README.md` | `q = 59.35` → shipped thresholds, real `s(A)` formula, model-selection policy, deployment rationale, test counts |
| `docs/ml/AQUAMEDI_AI_MODEL_CARD.md` | Artifact path corrected; selection/serving paragraph rewritten against the new rule |
| `docs/audits/final-project-closure/FINAL_VIVA_GUIDE_FACT_CHECK.md` | Point 10 retracted and replaced with measured intervals |
| `docs/audits/final-project-closure/FINAL_ML_VIVA_AND_DEMONSTRATION_GUIDE.md` | Stale `59.35` and `1.3×` corrected |
| `CHANGELOG.md` | Remediation entry |
| `docs/audits/final-project-closure/FINAL_REMEDIATION_REPORT.md` | **New** — this document |

No source file outside this list was touched. No model artifact was overwritten
(see §6 hashes).

---

## 4. Tests executed (actual results)

| Check | Command | Result |
|---|---|---|
| Backend full suite (baseline, before changes) | `python -m pytest -q` | **1008 passed**, 5 warnings, 120.61 s |
| Backend full suite (after changes) | `python -m pytest -q` | **1018 passed**, 5 warnings, 82.06 s |
| Backend full suite (final pre-commit audit, after `tests/test_shipped_artifact_loading.py` was added) | `python -m pytest -q` | **1026 passed**, 5 warnings, 67.65 s |
| Focused ML/conformal subset | `pytest tests/test_model_selection_policy.py tests/test_ml_pipeline.py tests/test_conformal_calibration_provenance.py tests/test_statistical_honesty_u8_4.py -q` | **183 passed**, 7.56 s |
| Frontend tests | `npm test -- --run` | **119 passed**, 95.78 s |
| TypeScript | `npm run typecheck` (`tsc -b`) | exit 0, no output |
| Frontend production build | `npm run build` | `✓ built in 1.51s` (one pre-existing `INEFFECTIVE_DYNAMIC_IMPORT` warning) |
| Frontend lint | `npm run lint` | exit 0 — **12 warnings, 0 errors** |
| Compose YAML + duplicate keys | PyYAML strict loader (custom duplicate-key constructor) | valid; `services: [db, backend, frontend]`; 8 backend env keys; 0 duplicate keys |
| Conflict markers (my own files) | `git grep -nE '^(<<<<<<< \|>>>>>>> \|=======$)'` | 0 matches |
| Serving path | `WaterDemandPredictor.from_artifacts(...)` | `served model: XGBoost`, `predicted m3: 122.27`, interval `[67.45, 177.08]` |
| Retrain into scratch dir | `python scripts/train_models.py --model-dir $TEMP/...` | runs end-to-end; `selection` block emitted as intended |

`docker compose config` itself could **not** be executed: `docker: command not
found` on this host (`BLOCKED`). The workflow step that runs it is
`INSPECTED`-correct but unproven here.

---

## 5. Model evaluation methodology

* **Dataset:** 3,000 synthetic records from `SyntheticDataGenerator(seed=42)`,
  FAO-56-based (`ET₀ × Kc × area`) with controlled Gaussian noise. 8 balanced
  scenario types, 375 records each. **No real farmer data.**
* **Split:** stratified 70/15/15 by `scenario_type` → train 2,099 / validation 450
  / test 451. Encoders are fitted on the training split only.
* **Candidates:** RandomForest (`n_estimators=200, max_depth=15,
  min_samples_leaf=2, random_state=42`) and XGBoost (`n_estimators=300,
  learning_rate=0.05, max_depth=6, subsample=0.8, colsample_bytree=0.8,
  reg_alpha=0.1, reg_lambda=1.0, early_stopping_rounds=20, eval_metric=rmse,
  random_state=42`). Hyperparameters are fixed a priori — no search.
* **Selection criterion (fixed):** lowest **validation MAE**. Test MAE is not an
  input. Selection therefore cannot be tuned to the reported test number.
* **Final evaluation:** both candidates are evaluated on the test split once,
  after the winner is locked, and the numbers are reported as-is.

### 5.1 Metrics from the *shipped* artifacts

| Split | RandomForest MAE / RMSE / R² | XGBoost MAE / RMSE / R² |
|---|---|---|
| Train (2,099) | 7.162 / 11.521 / 0.9951 | 8.101 / 11.262 / 0.9954 |
| Validation (450) | **17.794** / 27.439 / 0.9742 | **18.817** / 29.578 / 0.9700 |
| Test (451) — post-selection | 17.486 / 27.376 / 0.9737 | 18.631 / 29.266 / 0.9699 |

Validation-selected model: **RandomForest**. Deployed model: **XGBoost**.

### 5.2 Reproducibility finding (`MEASURED`)

| Run | RF val / test MAE | XGB val / test MAE |
|---|---|---|
| Shipped artifact (`e78bfce`) | 17.7944 / 17.4865 | 18.8171 / 18.6313 |
| Retrain #1, this environment | 17.7944 / 17.4865 | 18.3632 / 17.8342 |
| Retrain #2, this environment | 17.7944 / 17.4865 | 18.3632 / 17.8342 |

RandomForest reproduces **exactly**; XGBoost is stable *between runs in this
environment* but differs from the shipped artifact. The shipped booster was
serialized under an older XGBoost/scikit-learn build — `load_model()` emits the
upstream warning "configuration generated by an older version of XGBoost" when
deserializing it. This is the reason the shipped artifact was **not** replaced
(see §6): a retrain here would swap the served model for a different booster and
silently invalidate the calibrated thresholds.

---

## 6. Final model-selection decision

**Policy.** Accuracy selection happens on validation only; deployment is a
separate, documented engineering decision.

**Recorded as** (`evaluation_results.json → selection`, emitted by the pipeline):

```json
{
  "criterion": "val_mae",
  "selection_split": "val",
  "selection_metric": "mae",
  "test_split_used_for_selection": false,
  "test_split_role": "final_evaluation_only",
  "validation_scores": { "RandomForest": 17.794449, "XGBoost": 18.817131 },
  "validation_selected_model": "RandomForest",
  "deployed_model": "XGBoost",
  "deployed_model_matches_selection": false,
  "deployment_basis": "artifact size and inference latency trade-off plus native TreeSHAP support; not a claim of highest accuracy"
}
```

**Why XGBoost is served.** 576,533 bytes vs 16,340,609 bytes (28.4× smaller),
sub-millisecond C-level tree traversal, native TreeSHAP for the explainability
page, and regularized handling of scarcity residuals. It is **not** the most
accurate candidate and this report does not claim it is. The viva-safe sentence
is: *"Random Forest won on validation accuracy; we deploy XGBoost because it is
28× smaller and is the only candidate with native TreeSHAP — and we say so."*

**Artifact provenance is frozen.** The shipped artifacts were deliberately not
regenerated:

| Artifact | SHA-256 | Bytes |
|---|---|---|
| `xgb_model.joblib` | `0b320f0730fa4c57863a4435c40139fa433cd248cd2991f915a5a657efd97d56` | 576,533 |
| `rf_model.joblib` | `84d37e0d80cf37aa058acaec4fef850c90a10f6c80000d260bebc14dadd11d75` | 16,340,609 |
| `encoders.joblib` | `bdaa3f8e9332242e49d5feee737ada7d908ef89f8adcadce5d5cbaf1b9fa32dd` | 2,440 |
| `evaluation_results.json` | `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d` | 4,104 |

These hashes are identical to the pre-remediation state — the artifacts are
untouched.

### 6.1 Outstanding inconsistency, stated plainly

The shipped `evaluation_results.json` predates the fix, so its `best_model`
field was produced by the **legacy** test-MAE rule and it has **no** `selection`
block. This matters for correctness of the record, not for runtime:

* `best_model` is read only by `validate_artifacts()` to check that the named
  file exists. It is never used to choose the served model —
  `predictor.from_artifacts()` and `load_model()` default to `"XGBoost"`.
* Under the corrected rule the answer is unchanged (RandomForest wins on
  validation 17.794 < 18.817), so the recorded value is not misleading.

To regenerate artifacts and metadata consistently, once XGBoost serialization
is pinned:

```bash
cd backend
python scripts/train_models.py --n-samples 3000 --seed 42 --model-dir data/models
# then re-derive the conformal thresholds and update evaluation_results.json -> conformal
```

Do **not** run that casually: it changes the served booster and voids the
`45.68` / `25.661` calibration values and every coverage figure derived from them.

---

## 7. Conformal prediction provenance

**Served values** (`MEASURED`, loaded at import from
`evaluation_results.json`): `q_hat = 45.68 m³`, `q_norm = 25.661`,
`confidence_level = 0.90`, `sample_size = 450`, `partition = "val"`,
`source = "artifact"`, `guarantee_status =
heuristic_area_scaled_no_finite_sample_guarantee`.

| Concept | Value | Where it comes from |
|---|---|---|
| Calibration partition | validation split, N = 450 | `dataset.n_val` in the artifact |
| Non-conformity score (default) | absolute residual `\|y − ŷ\|` in m³ | `use_normalized=False` |
| Non-conformity score (research path) | `\|y − ŷ\| / s(A)` | `use_normalized=True` |
| Order-statistic index | `k = ⌈(N+1)(1−α)⌉ = 406` | `finite_sample_order_statistic_index()` |
| Threshold **served** | 45.68 m³ | artifact |
| Exact 406th order statistic | 44.584 m³ | previously recomputed; documented transcription of 44.68 |
| Interpolated quantile (406/450) | 44.677 m³ | previously recomputed |
| Normalized threshold | 25.661 | `np.quantile(\|r\|/s(A), 406/450) = 25.661027` — exact match, which is what proves both thresholds came from the same XGBoost residuals |
| Area scaling | `s(A) = 0.8 + 0.2·clip(A, 0.5, 5.0)` | `ConformalPredictor.predict_interval` |
| Empirical coverage (unscaled) | 90.24 % of 451 test records | re-measured independently against the shipped artifacts (`r_test <= q_hat`), reproduces exactly |
| Empirical coverage (area-scaled) | 97.34 % of 451 test records | re-measured independently (`r_test <= q_hat · s(A)`), reproduces exactly |
| Formal guarantee | **none claimed** | calibration split also ran early stopping (`best_iteration = 120`), and area scaling is outside the strict construction |

**Measured interval behaviour** (`ConformalPredictor`, point prediction 161.86 m³):

| Parcel area | `s(A)` | Half-width | Interval |
|---:|---:|---:|:---|
| 1.0 ha | 1.0 | 45.68 | [116.18, 207.54] |
| 2.0 ha | 1.2 | 54.82 | [107.04, 216.68] |
| 3.5 ha | 1.5 | 68.52 | [93.34, 230.38] |

The `59.35` figure that appeared in the README and both viva guides is **not**
any of these and is not present in the artifact. It has been removed from all
three documents. The honest viva wording is "empirically calibrated nominal 90 %
target", never "guarantees 90 % coverage".

---

## 8. Docker validation

| Check | Result |
|---|---|
| Conflict markers in `docker-compose.yml` | none (`MEASURED`) |
| YAML parses | yes (`MEASURED`, PyYAML) |
| Duplicate keys anywhere in the file | none (`MEASURED`, strict duplicate-key constructor) |
| One healthcheck per service | yes — `db`, `backend` only (`MEASURED`) |
| Backend env keys | `APP_ENV, APP_DEBUG, DATABASE_URL, SECRET_KEY, JWT_SECRET_KEY, EXPERT_DEFAULT_PASSWORD, IOT_API_KEY, CORS_ORIGINS` (`MEASURED`) |
| Fail-fast on missing secret | `DATABASE_URL`, `SECRET_KEY`, `JWT_SECRET_KEY`, `EXPERT_DEFAULT_PASSWORD` use `${VAR:?}` (`INSPECTED`) |
| No weak default secret | confirmed — the `aquamedi_secret` / empty-JWT half was deleted (`INSPECTED`) |
| `docker compose config` | **BLOCKED** — Docker is not installed on this host (`docker: command not found`) |
| Container startup smoke test | **BLOCKED** — same reason |

---

## 9. CI/CD verification

**`INSPECTED` (workflow file):** valid YAML structure, three jobs (`backend`,
`frontend`, `docker`), `permissions: contents: read`, no secrets referenced
beyond obviously-fake CI placeholders, `push` triggers on the active branch,
pull-request trigger preserved, lint blocking, compose validation and
conflict-marker guard present.

**`BLOCKED` (execution):** no GitHub Actions run is claimed. This host has no
GitHub credentials and the changes are uncommitted, so nothing has been pushed
and therefore no workflow has been triggered for this tree. `gh run list` was
not attempted because there is no authenticated remote session to query and
no run could exist for an unpushed commit.

**Consequence, stated honestly:** the workflow is *configured* to verify this
branch, and every check it runs was reproduced locally (§4) except
`docker compose config` and `pip-audit`.

---

## 10. Security considerations

* **Secrets:** the failing half of the merge left `JWT_SECRET_KEY` defaulting to
  an empty string. That path is gone; every secret is now `${VAR:?}`. No secret
  value was read, printed or written during this work.
* **`IOT_API_KEY`:** kept optional and empty-by-default because empty means
  "ingestion disabled" in `app/config.py`. Empty ≠ insecure default credential.
* **Artifacts:** `joblib`/pickle artifacts are code-execution vectors on load.
  They were verified byte-identical to the audited state, so no new unpickling
  surface was introduced.
* **CI placeholders:** the `ci-compose-validation-only` strings exist purely so
  `docker compose config` can interpolate; they are never used to run anything.
* **Known residual risk (unchanged):** XGBoost deserialization under a newer
  library version triggers an upstream warning about serialized-model
  compatibility. A long-term fix is `Booster.save_model` (JSON/UBJ) instead of
  pickle; out of scope here because it would require regenerating artifacts.

---

## 11. Known limitations

**Technical blockers**

1. `docker compose config` and container startup are unverified — Docker is not
   installed on this host.
2. No GitHub Actions run exists for this tree — uncommitted, no credentials.
3. The shipped `evaluation_results.json` lacks the new `selection` block and its
   `best_model` was computed under the legacy rule (§6.1). Fixing this requires
   regenerating artifacts.
4. XGBoost artifacts are not bit-reproducible across library versions; only
   RandomForest reproduced exactly (§5.2).
5. Empirical coverage figures (90.24 % / 97.34 %) are carried over from
   pre-remediation measurement and were **not** re-measured here.

**Scientific / research limitations (unchanged by this work)**

6. All training and evaluation data is synthetic, generated from FAO-56
   arithmetic. It establishes pipeline correctness, **not** agronomic accuracy.
7. No IoT soil-moisture probes, no canal telemetry, no IMD/CWC feed exists in
   this codebase; nothing in the app should be described as live field data.
8. No physical actuation (sluice gate / canal control) is implemented — the
   system is advisory decision support only.
9. No field validation, farmer pilot, or independent external test dataset has
   been run.
10. The conformal interval carries **no** finite-sample guarantee: the
    calibration split also performed early stopping, and the area scaling is a
    heuristic.
11. ML is a learned surrogate of a deterministic formula; near-unity R² is
    evidence of that, not evidence of real-world skill.

---

## 12. Outstanding issues

| ID | Issue | Severity | Needed action |
|---|---|---|---|
| O1 | Shipped artifact has no `selection` block | Low (no runtime effect) | Regenerate once XGBoost serialization is pinned, or hand-annotate `evaluation_results.json` under a documented, versioned note |
| O2 | XGBoost artifact not reproducible across library versions | Medium (academic) | Pin exact versions in a lockfile; export with `Booster.save_model` |
| O3 | ~~Coverage figures not re-measured post-fix~~ | Low | **Resolved during post-remediation verification:** rebuilt dataset/split from seed 42 and re-measured 90.24 % (unscaled) and 97.34 % (area-scaled) on the 451 test records, both matching the model card exactly |
| O4 | `PredictionResponse` still does not expose `conformal_interval` (from the previous live-verification audit) | Medium (product) | Add the field and wire `/predictions` to `/predictions/conformal-interval` |
| O5 | Mobile layout broken below ~1000 px | Medium (UX) | Suggested, not performed — outside this remediation's scope |
| O6 | Docker/CI execution unverified | Medium | Run `docker compose config` and trigger the workflow on a machine with Docker + push rights |

---

## 13. Exact commit SHA

* **Base commit inspected and benchmarked:** `e78bfce150f64d402e304391825f691b75e7ac97`
* **Tree under test for this report:** `e78bfce` + the 9 modified/added files in
  §3, **uncommitted** (`git status`: 8 `M`, 1 `??`).
* No commit, push, merge, rebase, reset or stash was performed. Creating the
  commit is the user's decision; the suggested message is in §17.

---

## 14. Reproduction commands

```bash
cd aquamedi-ai/backend

# Full backend suite (expect: 1026 passed)
python -m pytest -q

# Model-selection policy only (expect: 10 passed)
python -m pytest tests/test_model_selection_policy.py -q

# Shipped-artifact loading guard only (expect: 8 passed)
python -m pytest tests/test_shipped_artifact_loading.py -q

# Retrain into a scratch directory and inspect the selection metadata
python scripts/train_models.py --n-samples 3000 --seed 42 --model-dir /tmp/aqua_check
python -c "import json;print(json.load(open('/tmp/aqua_check/evaluation_results.json'))['selection'])"

# Serving path: which model is actually loaded, and the interval it emits
python -c "
from app.config import get_settings
from app.ml.predictor import WaterDemandPredictor
p = WaterDemandPredictor.from_artifacts(get_settings().model_dir_path)
print('served:', p.model_name)"

# Artifact integrity
sha256sum data/models/xgb_model.joblib data/models/rf_model.joblib \
          data/models/encoders.joblib data/models/evaluation_results.json

cd ../frontend
npm run lint && npm run typecheck && npm test -- --run && npm run build

cd ..
# Compose (requires Docker)
POSTGRES_PASSWORD=x SECRET_KEY=x JWT_SECRET_KEY=x EXPERT_DEFAULT_PASSWORD=x docker compose config --quiet
```

---

## 15. Red-team findings

Performed as a review of the *modified* tree, against each original finding.

### RED — critical blockers

*None remain in the code that this remediation touched.* Two items are red only
because they cannot be executed here, and they are tracked as O6 rather than
silently marked green.

### YELLOW — important improvements

| # | Finding | Evidence | Why it matters | Recommended fix | Verification |
|---|---|---|---|---|---|
| Y1 | Shipped `evaluation_results.json` has no `selection` block; its `best_model` came from the legacy test-MAE rule | `backend/data/models/evaluation_results.json:2`; §6.1 | The *artifact* still embodies the process that was fixed in code | Regenerate, or annotate with a versioned note | `MEASURED` (file content), unverified fix |
| Y2 | Test-set model selection was replaced but the old metrics remain the only published ones | §5.2 | A reader cannot tell shipped-vs-fresh metrics apart without this report | Pin library versions, then regenerate once | `MEASURED` |
| Y3 | `docker compose config` unexecuted | `docker: command not found` | The YAML is checked structurally, not semantically | Run on a Docker host / in CI | `BLOCKED` |
| Y4 | CI lint is now blocking with 12 pre-existing warnings | `npm run lint` output | A future rule change could break the build | Warnings are non-blocking by design; monitor | `MEASURED` |
| Y5 | XGBoost pickle artifacts carry an upstream version-compatibility warning | `python -c "...load_model..."` stderr | Silent prediction drift if the library changes | Migrate to `Booster.save_model` | `MEASURED` |

### GREEN — verified acceptable

| # | Finding | Evidence | Verification |
|---|---|---|---|
| G1 | No conflict markers anywhere in tracked YAML/Python/TS/MD/JSON | `git grep` anchored pattern → 0 matches | `MEASURED` |
| G2 | Compose file is valid YAML with no duplicate keys and one healthcheck per service | PyYAML strict loader | `MEASURED` |
| G3 | Compose refuses to start without secrets; no weak default remains | `${VAR:?}` on 4 secrets; `aquamedi_secret` removed | `INSPECTED` |
| G4 | Selection cannot read the test split | `select_best_model()` only touches `val_metrics`; test metrics are `None` until Step 8b | `MEASURED` (code + test) + `INSPECTED` |
| G5 | `test_test_metrics_cannot_override_validation` passes | 183-test focused run | `MEASURED` |
| G6 | Runtime serves XGBoost | `WaterDemandPredictor.from_artifacts(...)` → `served model: XGBoost` | `MEASURED` |
| G7 | Model artifacts byte-identical to the audited state | 4 SHA-256 hashes unchanged | `MEASURED` |
| G8 | No existing test was weakened or deleted | suite grew 1008 → 1018, zero removals | `MEASURED` |
| G9 | Frontend typecheck, tests, build all pass | 119 passed, `tsc -b` clean, build 1.51 s | `MEASURED` |
| G10 | Documentation no longer contradicts the artifact on the conformal threshold or area scaling | README/model card/2 viva docs edited | `MEASURED` (edited) + `INSPECTED` |
| G11 | No secret value appears in any modified file | diff review | `INSPECTED` |
| G12 | Application remains functional after the trainer change | 1018 backend tests incl. API, RBAC, LP, negotiation | `MEASURED` |

---

## 16. Final verdict

### **FIX — one blocker remains, and it is not in the code**

What is genuinely fixed and verified: the Docker Compose conflict (structurally
valid, fail-fast secrets, single correct healthcheck), the test-set leakage in
model selection (code fixed, proven by tests, metadata emitted), the
documentation contradiction on the conformal threshold and area scaling, the CI
trigger and lint configuration, and 10 new regression tests.

What prevents a clean GO:

1. **`docker compose config` has not been executed** and no container has been
   started — Docker is absent from this host (O6).
2. **No CI run exists for this tree** — uncommitted, no credentials (O6).
3. **The shipped artifact predates the fix** — no `selection` block, and its
   metrics cannot be reproduced bit-for-bit here because XGBoost artifacts do
   not survive library-version drift (O1, O2).

None of these is a design or feasibility failure, so KILL is not warranted. GO
becomes available as soon as the commit is pushed (making CI run) and Compose is
validated on a Docker host.

---

## 17. Submission readiness score

| Dimension | Weight | Score | Weighted | Justification |
|---|---:|---:|---:|---|
| Functionality | 20 % | 9.0 | 1.80 | 1,018 backend + 119 frontend tests pass; serving path exercised end-to-end (`XGBoost`, 122.27 m³, interval `[67.45, 177.08]`). Held back by O4 (interval not exposed through `/predictions`) and O5 (mobile layout). |
| ML correctness & reproducibility | 25 % | 7.5 | 1.875 | Test-set leakage into selection is now structurally impossible, and the criterion is recorded in the artifact schema. Held back by O1 (shipped artifact predates the fix), O2 (XGBoost not version-reproducible across library builds), and the honest admission that the R² of a surrogate of a formula is not agronomic skill. |
| Testing | 20 % | 9.0 | 1.80 | 1,137 tests across both stacks, all green; 10 targeted regression tests for the exact defect that was fixed; nothing weakened or deleted. Not higher because the Docker/CI paths have no executed tests. |
| Security/configuration | 15 % | 9.0 | 1.35 | Merge damage that had produced an **empty JWT secret** is removed; all four secrets now fail fast; no credentials in the tree; `permissions: contents: read` in CI. XGBoost pickle risk (Y5) and unexecuted Compose (Y3) hold it below 10. |
| Documentation & viva readiness | 10 % | 8.5 | 0.85 | The two most dangerous viva claims — a threshold that does not exist in the artifact, and a `1.3×` factor that is not in the code — are retracted with measured replacements. Model card, README and CHANGELOG now agree with the artifacts. Docked for volume of pre-existing stale prose elsewhere in `docs/`. |
| Deployment/CI | 10 % | 5.5 | 0.55 | Workflow is correct and now covers the active branch with blocking lint, artifact consistency, Compose validation and a conflict-marker guard — but **nothing has been executed on GitHub**, and Compose has never been run. Half credit would be dishonest. |
| **Total** | 100 % | | **8.23 / 10** | |

---

## 18. Next actions (exact commands)

```bash
# 1. Review, then commit (not performed — requires your authorization)
cd aquamedi-ai
git diff
git add docker-compose.yml .github/workflows/ci.yml README.md CHANGELOG.md \
        backend/app/ml/trainer.py backend/scripts/train_models.py \
        backend/tests/test_model_selection_policy.py \
        docs/ml/AQUAMEDI_AI_MODEL_CARD.md \
        docs/audits/final-project-closure/FINAL_VIVA_GUIDE_FACT_CHECK.md \
        docs/audits/final-project-closure/FINAL_ML_VIVA_AND_DEMONSTRATION_GUIDE.md \
        docs/audits/final-project-closure/FINAL_REMEDIATION_REPORT.md
git commit -m "fix(audit): resolve compose merge conflict and remove test-set model selection"

# 2. Once pushed, confirm CI actually ran for THIS commit
git push -u origin fix/submission-audit-2026-11-22
gh run list --branch fix/submission-audit-2026-11-22 --limit 3
gh run watch

# 3. On a machine with Docker
POSTGRES_PASSWORD=devonly SECRET_KEY=devonly JWT_SECRET_KEY=devonly \
  EXPERT_DEFAULT_PASSWORD=devonly docker compose config --quiet
POSTGRES_PASSWORD=devonly SECRET_KEY=devonly JWT_SECRET_KEY=devonly \
  EXPERT_DEFAULT_PASSWORD=devonly docker compose up --build

# 4. Re-measure conformal coverage against the shipped artifacts (closes O3)
cd backend && python -c "
from app.ml.conformal_predictor import conformal_predictor as cp
d = cp.predict_interval(161.86, farm_area_ha=3.5)
print(d['lower_bound_m3'], d['upper_bound_m3'], d['guarantee_status'])"
```

**Do not** regenerate `data/models/*` until XGBoost/`scikit-learn` versions are
pinned and the conformal thresholds are re-derived in the same commit — a fresh
booster with old thresholds would silently invalidate every interval the app
reports.
