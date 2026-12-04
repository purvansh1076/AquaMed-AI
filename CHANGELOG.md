# Changelog

## [Unreleased] — Complete audit remediation (2026-12-04)

- Docker: removed committed merge-conflict markers, resolved the split environment block (fail-fast secrets retained), removed the duplicate `backend.healthcheck` and pointed it at `/api/v1/health/ready`.
- ML integrity: model selection moved off the test split onto validation MAE (`trainer.select_best_model`); the test set is now evaluated only after the winner is locked. `evaluation_results.json` gains a `selection` block recording the criterion, both validation scores and the deployed model.
- CI: the active remediation branch now triggers the workflow, lint is blocking, and the workflow validates `docker-compose.yml` and rejects conflict markers.
- Docs: corrected the stale `q = 59.35 m³` conformal threshold to the shipped `q_hat = 45.68 m³` / `q_norm = 25.661`, documented the real area-scaling function `s(A) = 0.8 + 0.2·clip(A, 0.5, 5)`, and added `docs/audits/final-project-closure/FINAL_REMEDIATION_REPORT.md`.
- Tests: backend 1,026 passed (10 model-selection tests + 8 shipped-artifact loading tests); frontend 119 passed; TypeScript and production build clean.

## [Unreleased] — Submission audit fixes (2026-11-22)

- Phase 1: added frontend Dockerfile/nginx, LICENSE, fail-fast compose secrets, Render Postgres.
- Phase 2: removed auth bypass and hardcoded credentials; hardened JWT, rate limiting, CORS.
- Phase 3: truthful final_allocation, health/error handling, honesty fixes, conformal loading.
- Phase 4: ML honesty, conformal intervals, limitations and served-model justification.
- Phase 5: frontend robustness, lazy loading, error boundary, API hardening.
- Phase 6: deps, docs curation, security policy, archive audits.
- Phase 7: final verification (backend 843 passed, frontend 97 passed, build OK).

## [1.0.0] - 2026-11-22

Initial release.
