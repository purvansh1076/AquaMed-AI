# AquaMedi AI — Model Artifact Integrity (U8.2)

**Document ID:** `MODEL_ARTIFACT_INTEGRITY.md`
**Date:** November 28, 2026
**Method:** SHA-256 of every `*.json` and `*.joblib` under `backend/data/models/`, taken
immediately before the first edit and again after all edits and test runs.

---

## 1. Result

```
All 43 artifact files: IDENTICAL before and after.
```

Verified with a byte-level comparison of the two hash listings (`diff` of the sorted
`sha256sum` output): **empty output, 43/43 unchanged**.

No model was retrained, no artifact was regenerated, rewritten or reformatted, and no
serialization run was executed against `backend/data/models/`.

---

## 2. The Ten Requested Artifacts

| File | SHA-256 | Δ |
| :--- | :--- | :---: |
| `encoders.joblib` | `bdaa3f8e9332242e49d5feee737ada7d908ef89f8adcadce5d5cbaf1b9fa32dd` | unchanged |
| `rf_model.joblib` | `84d37e0d80cf37aa058acaec4fef850c90a10f6c80000d260bebc14dadd11d75` | unchanged |
| `xgb_model.joblib` | `0b320f0730fa4c57863a4435c40139fa433cd248cd2991f915a5a657efd97d56` | unchanged |
| `evaluation_results.json` | `a4285bc89dbb8d5080bdef739c3f724748d633e46d0091af356187f9f3c74a4d` | unchanged |
| `baseline_metrics_phase_b.json` | `32b08ef9e1e07e72a4a6410afed7e495247c5a1278528be2b94a40fdc8700350` | unchanged |
| `data_leakage_audit_phase_b.json` | `df6c32e8a8d216a67a76ae1ad3cec308ead768720fe1173523ab002ffe855c6b` | unchanged |
| `phase_d_simulation_results.json` | `a27fb4434c21dd5722fd08bb004978ca157255af7dcbb82bdf0f7b3096c87b6f` | unchanged |
| `phase_e_repeated_cv.json` | `6e1ab5a31c1e85ca9542f15d96b85419738c1ce5823b9124b45ffacc9107f20f` | unchanged |
| `allocation_strategy_comparison_phase_c.json` | `c914b4354f54c8c0b8e33319a746de83f95a473f3ce6fe29cf4fa7d66f94be2b` | unchanged |
| `candidate_v3/candidate_v3_regressor.joblib` | `4dc784cd4bf98941c2d87bf4ad851556fc9a83a756980bf9e883f7789d244ccc` | unchanged |

### 2.1 One requested filename does not exist

The mandate listed `candidate_v3_xgboost.json`. **No such file exists** in the repository.
The actual `backend/data/models/candidate_v3/` contents are:

```
candidate_metadata.json            d8b6468b2d1f15e6f137baa62f9a604dff8c40d173e5d12a66c870c64f81b4a4
candidate_v3_classifier.joblib     bf2b7528bc1b57e7c62e9d29222b5b176165463c231a6b7de9b3b7850412be0a
candidate_v3_preprocessor.joblib   85c0eafb173ce17f351df85afb1b0e819816ab8a776e639850c9be3b786b5b3c
candidate_v3_regressor.joblib      4dc784cd4bf98941c2d87bf4ad851556fc9a83a756980bf9e883f7789d244ccc
error_breakdown_by_crop_season.json 5c06767f9876d974b80a374f76ccecb720d448709cabcaf4ab43bc92c9659660
feature_schema.json                2bb4396abad01a65f1c9c954f558cfa4d679f65987384d4bb985d9aa9358e4de
split_metadata.json                566b0d74d0d44a18ef9b1f5f20de92374438b3e576965e6568ffa3f8582c8977
test_ablations.json                17f4265e01a5d1e60fee42353b733779b6e6f5ec2e6c296fc882bbc302eca34d
two_stage_config.json              c16539fbea58a83636aae54046b985d425f7349ca252aa4cbf37c8250e30aad2
two_stage_metrics.json             3c0379040178cafb82ac5dae1385d086b001940ed89fbe1eea70ec81f9447da7
validation_ablations.json          f23be5afb6df1ce1269fa33b525da0e0f90ca761ff874d195bf53e3852e30e31
```

The candidate-v3 shadow model is a two-stage regressor + classifier, not an XGBoost JSON
dump. `candidate_v3_xgboost.json` appears to be a stale entry carried over from the U8.1
§10 manifest, which also lists several other paths that do not exist
(`candidate_v3_feature_metadata.json`, root-level `feature_importance.json`,
`performance_comparison.json`, `pipeline_summary.json`). That manifest should not be used
as an integrity baseline.

---

## 3. Full Inventory (43 files)

`backend/data/models/` top level:

```
allocation_strategy_comparison_phase_c.json  c914b435…
baseline_metrics_phase_b.json                32b08ef9…
data_leakage_audit_phase_b.json              df6c32e8…
encoders.joblib                              bdaa3f8e…
evaluation_results.json                      a4285bc8…
phase_d_simulation_results.json              a27fb443…
phase_e_repeated_cv.json                     6e1ab5a3…
rf_model.joblib                              84d37e0d…
xgb_model.joblib                             0b320f07…
```

`candidate_v1/` (12 files), `candidate_v2/` (12 files), `candidate_v3/` (11 files) — all
unchanged; full digests are reproducible with:

```
cd backend && find data/models -type f \( -name "*.json" -o -name "*.joblib" \) \
  | sort | xargs sha256sum
```

---

## 4. Consequence for the Calibration Finding

Because `evaluation_results.json` had to remain byte-identical, the ~2.5% discrepancy
between the recorded `q_hat_m3 = 45.68` and the recomputed exact order statistic
`44.584 m³` could **not** be corrected in the artifact. It is instead:

* recorded as a pinned expectation in
  `test_served_threshold_is_conservative_relative_to_exact_order_statistic`,
* documented in `CONFORMAL_STATISTICAL_VALIDATION.md` §3.1,
* surfaced at runtime through `provenance_source = "artifact"` and the conservative
  `guarantee_status` label.

No artifact write was attempted, and none occurred.
