# EcoScan — Smart E-Waste Management & Recycling Platform

> **B.E. Computer Science mini-project** | AI classification · recycler discovery · role-based pickup management

EcoScan connects citizens, recycling organizations, and administrators through
a React frontend and a FastAPI/SQLAlchemy backend. It reuses the repository's
seven-class EfficientNet-B0 e-waste model and provides confidence-aware
disposal guidance, location-based discovery, and an audited pickup workflow.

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

The classifier uses actual ONNX inference when model files are available. It
prefers `models/onnx/efficientnet_b0_int8.onnx`, then
`models/onnx/efficientnet_b0_fp32.onnx`. These model artifacts are
intentionally git-ignored; copy them from your project model storage into
those paths on a fresh clone. Without model weights, the API reports an
explicit manual-category fallback and never fabricates predictions. The
ordered seven model labels are defined in [classes.json](./classes.json).

## Local demonstration accounts

Run `python -m backend.db.seed` to create the demo accounts and demonstration
records in the configured local database.

Seeding is idempotent and preserves existing passwords. To explicitly repair
the four documented demo passwords in a development database, run
`python -m backend.db.seed --reset-demo-passwords`. This option refuses to run
when `ENVIRONMENT=production`; it does not delete or recreate accounts, pickup
history, or other project data.

| Role | Email | Password |
|---|---|---|
| Citizen | `user@citizendemo.in` | `UserPassword@123` |
| Verified demo organization | `vendor@kspcb-demo.in` | `VendorPassword@123` |
| Pending demo organization | `pending@peenya-demo.in` | `VendorPassword@123` |
| Administrator | `admin@ecoscan.org` | `AdminPassword@123` |

These credentials are strictly for local evaluation. Seeded organizations are
marked **DEMO SAMPLE**. Their seeded approval status is test data, not evidence
of real regulatory authorization. Do not seed demo users or credentials in
production.

## MVP functionality

- **Citizens:** register and sign in; upload or capture an item photo; inspect
  predicted category, confidence, and safe-disposal guidance; correct a
  category; find verified organizations on a Leaflet/OpenStreetMap map; request,
  track, and cancel eligible pickups; view notifications and account details.
- **Organizations:** register pending verification; after approval, view
  incoming requests, accept or reject eligible requests, schedule collections,
  update pickup/recycling state, and view collection statistics.
- **Administrators:** approve or reject organizations, manage accounts and
  waste categories/guidance, monitor pickups, and view database-derived
  analytics.
- **AI:** uses real model inference when weights are installed, supports the
  seven labels in `classes.json`, and requests manual selection below the
  configurable confidence threshold (`CONFIDENCE_THRESHOLD`, default `0.65`).
- **Location:** uses optional browser geolocation, manual location search,
  cached/rate-limited OpenStreetMap geocoding, distance sorting, and Google
  Maps direction links.
- **Privacy and authorization:** backend JWT and role checks are authoritative.
  Pickup private details are access-controlled, and staged photos require
  explicit user consent and have metadata removed.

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
py -3.12 -m pytest -q
npm --prefix frontend run build
```

Backend tests use isolated SQLite databases. Environmental impact metrics are
explicitly estimates based on entered or category-average weights and
documented category factors; they are not measured emissions data.

## Configuration and deployment notes

- Copy `.env.example` to `.env`. Never commit `.env` or private credentials.
- Production requires `ENVIRONMENT=production` and a strong
  `JWT_SECRET_KEY`. Set exact allowed frontend origins in `CORS_ORIGINS`.
- SQLite is the local default. PostgreSQL can be selected with a SQLAlchemy
  `DATABASE_URL` and its matching driver.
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
