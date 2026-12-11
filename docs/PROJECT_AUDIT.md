# EcoScan Project Audit

## Scope and baseline

This repair branch is based on the latest `master` commit (`cf9f98a`). The
repository already contains the React/Vite frontend, FastAPI API, SQLAlchemy
models, role-based pickup workflows, ONNX classifier, and legacy Streamlit
application; the architecture was retained.

## Findings and corrections

| Area | Finding | Correction / verification |
|---|---|---|
| Demo authentication | Seeding created accounts only when missing. Existing users could keep stale passwords, inactive status, or an incorrect role. Application startup does not seed demo users. | Seeding now repairs demo roles, active status, and demo organization profiles without changing existing passwords. `--reset-demo-passwords` is an explicit development-only option. Login and `/api/auth/me` are tested for all four published demo roles. |
| Seed idempotency | Demo pickups were added whenever the database contained fewer than four total requests, although the seed creates only three demo requests. Re-running the seed duplicated demo history. | Seed detects existing `ECO-DEMO-*` tracking IDs. Regression tests verify repeated seeding preserves pickup history. |
| Login UX | Profile-fetch errors were swallowed after token issuance, and the login form showed the same generic message for unrelated failures. | A failed profile fetch now clears the incomplete session and is surfaced. The UI distinguishes invalid credentials, inactive accounts, unavailable backend, invalid API endpoint/URL, server errors, and profile retrieval failures. |
| CI | The latest Actions run (`47679379952`) failed in flake8 on legacy `src/model/` style warnings; pytest was skipped. The workflow also targeted `tests/unit/`, used outdated branch names, and omitted the frontend build. | CI now targets `master`, `develop`, and PRs to either; lints backend/tests for high-signal errors; runs `pytest tests/`; installs Node dependencies and builds the frontend. The configured lint command passes locally. |
| AI and uploads | The legacy `/predict` route bypassed the honest no-weights fallback. Fallback mode did not validate image bytes. All three image-upload routes read the entire file before enforcing the 10 MB limit. | Both prediction routes use the classifier fallback; fallback validates image integrity and returns manual-selection-only output. Uploads read at most the configured limit plus one byte. Oversize and corrupt-image cases are tested. |
| Location | Partial coordinate pairs could be combined with default coordinates. Valid zero coordinates were reported as defaults. | Latitude/longitude ranges and paired-input rules are enforced; zero values are preserved. Tests cover both nearby-organization and legacy recycler endpoints. |
| Configuration and privacy | Production accepted placeholder/short JWT secrets and wildcard CORS. Geocoding failures could log the user's search query. | Production now rejects weak/placeholder JWT secrets and wildcard CORS. Geocoding logs record failure type without logging the submitted location. |
| Startup and deployment dependencies | Database initialization errors were logged as warnings while the API continued starting. PostgreSQL URLs could be configured without the required psycopg2 driver installed. | Startup now logs and re-raises database initialization failures. PostgreSQL driver dependency is included in both dependency manifests. |

## Existing functionality verified

- Citizen, organization/vendor, and admin authentication and backend-enforced role
  access.
- Pickup request ownership, privacy-filtered views, atomic acceptance,
  cancellation, lifecycle transitions, and audit history.
- Database-derived admin and organization dashboard endpoints.
- Image upload validation, confidence/manual-selection behavior, scan correction,
  and opt-in photo staging.
- Verified-organization filtering, category filtering, distance sorting, and
  location input validation.
- The local ONNX model loaded successfully and classified a real battery dataset
  image as `battery` with confidence `0.9994`. Model assets are not tracked by Git.

## Validation

- Backend: `py -3.14 -m pytest -q` — **64 passed**.
- Lint: `py -3.14 -m flake8 backend/ tests/ --select=E9,F63,F7,F82,F401 --per-file-ignores=backend/db/init_db.py:F401` — **0 findings**.
- Frontend: `npm --prefix frontend run build` — **passed**. Vite reports a
  non-blocking JavaScript chunk-size warning.
- GitHub Actions: the latest remote run failed before tests at the legacy lint
  step. The repaired workflow has not yet run on this branch; it runs on pushes
  to `master`/`develop` and pull requests targeting those branches.

## Remaining limitations and deployment readiness

- Fresh clones do not contain ONNX weights. Inference therefore uses the explicit
  manual-category fallback until model assets are supplied separately.
- Geocoding outside the offline Bengaluru index depends on OpenStreetMap
  Nominatim availability and its usage policy.
- Frontend verification currently consists of a production build; there is no
  dedicated JavaScript component/E2E test runner.
- Seeded organizations and their credentials are academic demo data, not proof
  of real-world authorization. Do not use demo credentials in production.
- Production deployment still requires a strong secret, trusted CORS origins,
  a provisioned PostgreSQL database, backups/durable private photo storage, real
  verified recycler data, and separately managed model files.

The project is suitable for local academic evaluation after running the database
seed command, but it is **not production-ready without the deployment items
above**.
