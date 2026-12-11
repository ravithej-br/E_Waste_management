# EcoScan — Smart E-Waste Management & Recycling Platform

> **B.E. Computer Science mini-project** | AI classification · recycler discovery · role-based pickup management

EcoScan connects citizens, recycling organizations, and administrators through
a React frontend and a FastAPI/SQLAlchemy backend. It can use the seven-class
EfficientNet-B0 ONNX model when locally supplied; without it, image uploads are
validated and users must choose a category manually.

## Architecture and technology stack

- **Frontend:** React, Vite, Tailwind CSS, and Axios. The client calls the
  backend API and does not make authorization decisions.
- **Backend:** Python and FastAPI, with SQLAlchemy models and Pydantic request
  validation. Role and ownership checks are enforced by backend dependencies
  and workflow services.
- **Persistence:** SQLite is the local default; PostgreSQL is supported through
  `DATABASE_URL`. Startup initializes the schema and seeds missing waste
  categories only.
- **AI:** ONNX Runtime with EfficientNet-B0 when model artifacts are installed;
  otherwise users select a category manually.
- **Maps:** database-backed, active approved organizations; OpenStreetMap
  Nominatim geocoding; Google Maps direction links.

## Quick start

Prerequisites: Python 3.10+, Node.js 18+, and npm.

### Windows PowerShell

```powershell
git clone https://github.com/ravithej-br/E_Waste_management.git
cd E_Waste_management
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
Copy-Item .env.example .env
py -c "import secrets; print(secrets.token_urlsafe(48))"
# Put the generated value in .env as JWT_SECRET_KEY=...
python -m backend.db.seed
npm --prefix frontend ci
```

Start the backend and frontend in separate terminals from the repository root:

```powershell
# Terminal 1
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload

# Terminal 2
npm --prefix frontend run dev
```

Open <http://localhost:5173>. Interactive API documentation is at
<http://localhost:8000/docs>. Vite proxies `/api`, `/health`, and `/classes`
to the local backend. Configure `VITE_API_URL` in `frontend/.env` only when
using a different API host.

### AI model files

The classifier initializes ONNX Runtime with
`models/onnx/efficientnet_b0_int8.onnx`, then tries
`models/onnx/efficientnet_b0_fp32.onnx`. Model artifacts are git-ignored and
are not distributed in this repository. Obtain the actual model files from
your authorized project/model storage and copy them into `models/onnx/` with
one of those exact filenames. Do not substitute placeholder or unrelated
weights. Restart the backend and check `/health`: `model_available` must be
`true` and `model_loaded` must name the loaded file. If weights are absent or
cannot initialize, `/health` reports `manual_fallback` and prediction
responses require manual category selection; no AI prediction is fabricated.
The model label order is in [classes.json](./classes.json).

For example, after receiving an authorized model artifact on Windows:

```powershell
New-Item -ItemType Directory -Force models\onnx
Copy-Item "C:\path\to\provided\efficientnet_b0_int8.onnx" `
  "models\onnx\efficientnet_b0_int8.onnx"
```

If only the FP32 artifact is supplied, use
`efficientnet_b0_fp32.onnx` as the source and destination filename instead.

## Administrator access

Use the administrator account already provisioned in the configured database;
obtain its login details from the database owner through a private channel.
The application does not put administrator credentials in frontend code or
documentation. Startup and the database initialization command preserve
existing user accounts and do not create or delete demo citizens,
organizations, or administrator accounts. Previously stored demo
organizations are excluded from operational access and recycler search, but
their records are not automatically deleted.

## MVP functionality

- **Citizens:** register and sign in; upload or capture an item photo; inspect
  predicted category, confidence, and safe-disposal guidance when the model is
  configured; correct a category; search active, administrator-approved
  organizations; request,
  track, and cancel eligible pickups; view notifications and account details.
- **Organizations:** register pending verification; after approval, view
  incoming requests, accept or reject eligible requests, schedule collections,
  update pickup/recycling state, and view collection statistics.
- **Administrators:** approve or reject organizations, manage accounts and
  waste categories/guidance, monitor pickups, and view database-derived
  analytics.
- **AI:** uses real model inference only when the ONNX weights are installed,
  supports the seven labels in `classes.json`, and requests manual selection below the
  configurable confidence threshold (`CONFIDENCE_THRESHOLD`, default `0.65`).
  Uploads accept JPEG, PNG, and WebP files up to 10 MB and 40 megapixels.
- **Location:** uses optional browser geolocation, manual location search,
  cached/rate-limited OpenStreetMap geocoding, distance sorting, and Google
  Maps direction links. Legacy records in `backend/bengaluru_recyclers.json`
  are unverified and excluded from search/map results; their address,
  coordinates, contacts, authorization, and operating hours have not been
  confirmed.
- **Privacy and authorization:** backend JWT and role checks are authoritative.
  Pickup private details are access-controlled, and staged photos require
  explicit user consent and have metadata removed.

Notifications are in-app only; email, SMS, and push delivery are not
implemented. Environmental impact figures are estimates, not measured data.
See [docs/API.md](./docs/API.md) for the endpoint and authorization reference.

## Repository layout

```text
backend/       FastAPI auth, AI, organizations, pickups, admin, database
frontend/      React + Vite + Tailwind role-based web application
src/           Training, model preprocessing, class loading and guidance
models/        Local ONNX/checkpoint artifacts (git-ignored)
data/          Local database, uploads and training data (git-ignored)
tests/         Backend API and business-rule tests
docs/API.md    REST API reference
classes.json   Ordered model labels shared by training and inference
config.py      Environment and project configuration
.env.example   Local configuration template
```

## Tests and build

```powershell
py -m pytest tests/ -v --tb=short
py -m flake8
npm --prefix frontend ci
npm --prefix frontend run build
```

Backend tests use isolated SQLite databases. Environmental impact metrics are
explicitly estimates based on entered or category-average weights and
documented category factors; they are not measured emissions data.

## Configuration and deployment notes

- Copy `.env.example` to `.env`; set a persistent random `JWT_SECRET_KEY` of
  at least 32 bytes. Short and placeholder keys are rejected. If unset in
  development, a temporary key is generated and tokens expire when the server
  restarts. Production requires an explicit key.
- Never commit `.env` or private credentials. Set exact allowed frontend
  origins in `CORS_ORIGINS`.
- Backend settings include `ENVIRONMENT`, `DATABASE_URL`, `JWT_SECRET_KEY`,
  `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `CONFIDENCE_THRESHOLD`,
  `CORS_ORIGINS`, `RATE_LIMIT_PER_MIN`, and `NOMINATIM_USER_AGENT`.
  `VITE_API_URL` belongs in `frontend/.env` when the API is not served through
  the local Vite proxy.
- SQLite is the local default. PostgreSQL can be selected with a SQLAlchemy
  `DATABASE_URL` and its matching driver.
- Database initialization seeds only waste categories. It performs no
  automatic demo cleanup or demo account creation. Back up `data/ecoscan.db`
  before applying separately managed schema changes; automatic migrations
  are not included.
- Provide the ONNX model separately when deploying if real inference is
  required. Do not expose model or upload directories as public static files.
- The public Nominatim geocoder has usage limits. Keep requests cached and do
  not use it for bulk/high-volume geocoding.
- Before public deployment, use HTTPS, production secret management,
  database migrations/backups, durable private photo storage, and verified
  real-world recycler authorization records.

Disposal guidance is informational and educational, not formal legal or
certified hazardous-materials advice. Follow current local regulations and
consult certified recycling professionals.
