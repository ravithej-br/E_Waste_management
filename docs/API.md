# EcoScan REST API

Local base URL: `http://localhost:8000`. Interactive OpenAPI documentation is
available at `/docs`.

Protected endpoints require `Authorization: Bearer <access_token>`. The API
enforces authorization independently of frontend navigation.

## Authentication

| Method | Path | Access |
|---|---|---|
| POST | `/api/auth/register` | Public; creates a citizen or pending organization. Admin self-registration is rejected. |
| POST | `/api/auth/login` | Public; accepts `email_or_username` and `password`. |
| POST | `/api/auth/token` | Public; OAuth2 form for Swagger UI. |
| GET | `/api/auth/me` | Authenticated |
| PUT | `/api/auth/me` | Authenticated; own profile only |

Organization registration requires organization name, authorization/license
reference, service PIN, and accepted categories. It remains pending until
administrator verification. Seeded demo organizations are sample records and
do not establish real-world authorization. Demo sample profiles are excluded
from operational endpoints and public discovery without deleting their records.

## AI and categories

| Method | Path | Access |
|---|---|---|
| POST | `/api/ai/predict` | Public prediction; optionally stores scan metadata for the authenticated user |
| GET | `/api/ai/scans/my` | Authenticated; own scans |
| PATCH | `/api/ai/scans/{scan_id}/correct` | Authenticated; own scan only |
| GET | `/api/categories` | Public active categories and disposal guidance |

`POST /api/ai/predict` accepts multipart field `file` and query options
`threshold`, `center_crop_fraction`, `photo_consent`, and `save_scan`. Accepted
extensions are JPG/JPEG, PNG, and WebP; maximum size is 10 MB. The confidence
threshold defaults to `0.65`. Image content must match the extension/MIME and
must not exceed 40 megapixels. Low-confidence predictions require manual
selection. Photo staging is opt-in and strips image metadata.

The legacy `GET /recyclers` endpoint reads `backend/bengaluru_recyclers.json`
and returns only records explicitly marked `verified`. Current bundled records
are unverified, so this endpoint returns no centers until the records have
been confirmed. Use database-backed `/api/organizations/nearby` for active,
administrator-approved organization profiles.

## Organizations and geocoding

| Method | Path | Access |
|---|---|---|
| POST | `/api/organizations/register` | Public; creates pending organization |
| GET | `/api/organizations/nearby` | Public; verified organizations only |
| GET | `/api/organizations` | Public; verified organizations only |
| GET | `/api/organizations/{org_id}` | Public; verified organizations only |
| GET | `/api/organizations/me` | Organization account |
| PUT | `/api/organizations/me` | Organization account; own profile |
| GET | `/api/geo/geocode?q=...` | Public; cached/rate-limited geocoding |

Nearby search accepts `lat`, `lon`, `category`, `search`, `max_distance_km`,
and `limit`. Coordinates default to Bengaluru when omitted. Browser
geolocation is optional; the UI also supports manual location entry. Public
discovery returns active, administrator-approved, non-demo organization
profiles stored in the database. Legacy static recycler records are marked
unverified and excluded until their details are confirmed.

## Pickup requests

| Method | Path | Access |
|---|---|---|
| POST | `/api/pickups` | Citizen; create own request |
| GET | `/api/pickups/my` | Citizen; own requests |
| GET | `/api/pickups/my/summary` | Citizen; own aggregate metrics |
| GET | `/api/pickups/{id}` | Request owner, assigned organization, admin, or an approved organization eligible for an open request |
| PATCH | `/api/pickups/{id}/cancel` | Request owner or authorized workflow actor |
| GET | `/api/pickups/{id}/events` | Request participant or admin |
| POST | `/api/pickups/upload-photo` | Authenticated; stages an explicitly supplied pickup photo |
| GET | `/api/pickups/{id}/photo` | Request owner, assigned organization, admin, or eligible approved organization for an open request |
| GET | `/api/pickups/organization?scope=...` | Approved organization; `incoming`, `active`, `history`, or `all` |
| POST | `/api/pickups/{id}/accept` | Approved organization; atomically claims eligible request |
| POST | `/api/pickups/{id}/reject` | Approved organization; targeted/assigned request |
| POST | `/api/pickups/{id}/schedule` | Approved assigned organization |
| POST | `/api/pickups/{id}/mark-picked-up` | Approved assigned organization |
| POST | `/api/pickups/{id}/complete` | Approved assigned organization |
| PATCH | `/api/pickups/{id}/status` | Approved organization or admin; transition rules apply |

The UI displays canonical statuses `PENDING`, `ACCEPTED`, `REJECTED`,
`SCHEDULED`, `PICKED_UP`, `RECYCLED`, and `CANCELLED`. The database uses
internal values including `requested`, `declined`, and `completed`. Each
transition is recorded in the request event history. Open requests can be
accepted only by active approved organizations that accept the category and
are within their configured service radius. Pickup creation validates active
categories, preferred dates, and ownership of any linked scan.

## Administration

All `/api/admin/*` routes require an administrator token.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/admin/dashboard` | Platform counts and collection totals |
| GET | `/api/admin/analytics` | Monthly/category trends, organization performance, and labeled estimates |
| GET | `/api/admin/users` | Search/filter accounts |
| PATCH | `/api/admin/users/{user_id}` | Activate/deactivate account |
| GET | `/api/admin/organizations` | List organizations and verification states |
| PATCH | `/api/admin/organizations/{org_id}/verification` | Approve, reject, suspend, or reset verification |
| GET | `/api/admin/pickups` | Monitor requests |
| GET | `/api/admin/categories` | List all categories |
| POST | `/api/admin/categories` | Create category |
| PUT | `/api/admin/categories/{category_id}` | Update category and guidance |
| DELETE | `/api/admin/categories/{category_id}` | Delete/deactivate category |

## Notifications

`GET /api/notifications`, `PATCH /api/notifications/{id}/read`, and
`PATCH /api/notifications/read-all` are available to authenticated accounts
and operate only on the caller's notifications. Pickup lifecycle and
organization-verification alerts are in-app only; email, SMS, and push
delivery are not implemented.
