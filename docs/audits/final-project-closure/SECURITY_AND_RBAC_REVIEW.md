# Security and Access Control Review

**Scope:** authentication, server-side RBAC, secrets handling, input validation and error hygiene, re-checked after
U8.2–U8.5.

---

## 1. Authentication model

| Path | Behaviour |
|---|---|
| `POST /api/v1/auth/guest` | Issues a `farmer_guest` token with no password (intentional frictionless portal entry) |
| `POST /api/v1/auth/expert/login` | Email/username + password; rate-limited; lockout on repeated failure |
| `GET /api/v1/auth/me` | Returns identity/role/permissions from the token |
| `POST /api/v1/auth/logout` | Client-side session termination |

`get_current_identity` in `backend/app/api/deps.py`:

* requires a bearer token in **every** environment;
* decodes and verifies the HMAC-SHA256 signature against `settings.jwt_secret_key`;
* raises 401 `unauthorized` when absent, 401 `invalid_token` when invalid/expired.

Its docstring states explicitly: *"A valid token is required in every environment. There is no development or
test authentication bypass."* No environment branch reintroduces one.

---

## 2. Role matrix (enforced server-side)

| Capability | Farmer guest | Expert | Admin |
|---|---|---|---|
| Single/batch prediction | ✅ | ✅ | ✅ |
| Conformal interval | ✅ | ✅ | ✅ |
| Agronomy diagnosis | ✅ | ✅ | ✅ |
| IoT ingest/status | ✅ (if configured) | ✅ | ✅ |
| Full scenario run | ❌ 403 | ✅ | ✅ |
| Conflict detection | ❌ 403 | ✅ | ✅ |
| LP allocation | ❌ 403 | ✅ | ✅ |
| Negotiation / mediation | ❌ 403 | ✅ | ✅ |
| Expert dashboards / reports | ❌ 403 | ✅ | ✅ |

`require_farmer_or_expert` accepts `farmer_guest | expert | admin` and rejects anything else with 403.
`require_expert` rejects `farmer_guest` with 403 and logs the attempt; unknown roles also get 403.

`test_security_rbac.py` (13 passing tests) asserts exactly this matrix, including that a guest receives 403 on
scenario run, conflict, LP allocation and negotiation, and that expert tokens succeed.

---

## 3. Credentials and secrets

| Item | Finding |
|---|---|
| JWT signing key | `jwt_secret_key` has a validator that **raises** when empty. No embedded secret |
| Database URL | Required by validator; no embedded credentials |
| Default expert password | `expert_default_password = ""` by default → the convenience login is **disabled** unless the operator sets it. Compared with `hmac.compare_digest` |
| Provisioned users | PBKDF2-HMAC-SHA256, 100 000 iterations, random salt, constant-time verification |
| IoT ingestion | `iot_api_key = ""` → ingestion disabled unless configured |
| Placeholder `secret_key` | `"CHANGE_ME_IN_PRODUCTION"` exists in `config.py` but is **unused** (JWT uses `jwt_secret_key`); it cannot authenticate anything |
| Repository | No `.env` with live secrets is tracked; tests use fixture secrets |

No hardcoded production credential, no client-side authentication fallback, and no secret in frontend code or
static assets.

---

## 4. Abuse resistance

* Login rate limiter: 5 attempts per `(client_ip, identifier)` then 900 s lockout, HTTP 429 with
  `retry_after_seconds`.
* Failed-login responses state remaining attempts but do not reveal whether the identifier exists.
* Token expiry: 8 h expert, 24 h guest.
* Tokens are signed, not encrypted; no password or hash is placed in the payload.

---

## 5. Input validation and error hygiene

* Pydantic request models enforce bounds (e.g. area > 0, confidence in (0,1), non-negative demand); invalid input
  yields 422 without echoing internal state.
* 4xx error bodies use a stable `{error, detail, status_code}` shape with human-readable text and no stack traces.
* Unexpected exceptions are handled by the application error handlers; `raise_server_exceptions=False` in tests
  confirms a JSON error rather than a traceback leak.
* CORS is an explicit allow-list (`localhost:5173`, `localhost:3000` plus loopback equivalents), not `*`.

---

## 6. Findings

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| S-01 | — | No dev/test auth bypass | Verified |
| S-02 | — | Guest denied expert-only routes | Verified (13 tests) |
| S-03 | — | No default/blank password accepted | Verified (`""` disables the path) |
| S-04 | — | PBKDF2 + constant-time compare | Verified |
| S-05 | Info | Unused placeholder `secret_key` field | Documented; unused, cannot authenticate; removal would be cosmetic |
| S-06 | Info | Guest sessions are unauthenticated by design | Documented limitation of the demo portal, not a defect; no write access to expert operations |

No authentication or RBAC behaviour was weakened at any point in U8.2–U8.5, and no test was adjusted to make
security assertions pass.
