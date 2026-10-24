# ChargeShare AI backend

This FastAPI service is the backend foundation for the ChargeShare AI prototype. Charging, energy, and payments are simulated; this service does not deliver electricity or move real money.

## Setup

Run these commands from `backend/` in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

For production/runtime installation, install `requirements.txt`. For development and tests, install `requirements-dev.txt`, which includes the runtime requirements plus pytest and httpx:

```powershell
pip install -r requirements-dev.txt
```

Set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `DATABASE_URL`, and `CORS_ORIGINS` as environment variables. Do not add or use a Supabase JWT secret: access tokens are verified against the project's ES256 JWKS endpoint. Never commit environment values.

## Run

For a production host, use the platform-provided `PORT`:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Use `--port 8000` for a local default when `PORT` is not provided. `--reload` is for development only and must not be used in production. Binding to `0.0.0.0` lets a phone on the same Wi-Fi network reach the backend.

## Current endpoints

- `GET /health`
- `GET /profiles/me`
- `PATCH /profiles/me`
- `POST /profiles/me/roles` with `{ "role": "is_host" }` or `{ "role": "is_driver" }`
- `POST /chargers` (host only)
- `GET /chargers/mine` (host only)
- `GET /chargers/mine/{id}` (host only)
- `PATCH /chargers/mine/{id}` (host only)
- `POST /chargers/mine/{id}/deactivate` (host only)
- `GET /chargers/nearby` (authenticated driver discovery; public listing fields only)
- `GET /chargers/{id}` (authenticated driver; active public charger fields only)
- `GET /chargers/{id}/availability?start_time=...&end_time=...` (authenticated driver; overlapping public slots)
- `POST /bookings` (authenticated driver; simulated booking)
- `GET /bookings/mine` (authenticated driver)
- `POST /bookings/{id}/cancel` (booking driver)
- `GET /bookings/{id}/access` (booking driver; confirmed or completed bookings only)
- `GET /host/bookings` (authenticated host)
- `POST /host/bookings/{id}/accept` and `/reject` (booking host)
- `POST /bookings/{id}/session/start` (booking driver; simulated session)
- `POST /bookings/{id}/session/finish` (booking driver or charger host; simulated session)
- `GET /bookings/{id}/session` (booking driver or charger host)
- `POST /bookings/{id}/review` (completed booking driver; one review per booking)
- `POST /reports` (authenticated driver or host; booking or charger report)
- `GET /reports/mine` (authenticated reporter)
- `GET /host/chargers` (host-owned chargers)
- `GET /host/bookings/upcoming` and `/history` (host-owned bookings)
- `GET /host/earnings` (completed host bookings; simulated)
- `POST /vehicles` (driver only)
- `GET /vehicles/mine` (driver only)
- `DELETE /vehicles/mine/{id}` (driver only; blocked for actively booked vehicles)
- `POST /chargers/mine/{id}/slots` (host only)
- `GET /chargers/mine/{id}/slots` (host only)
- `DELETE /chargers/mine/{id}/slots/{slot_id}` (host only)

There is intentionally no unauthenticated public charger listing endpoint. A charger's exact address, exact coordinates, and access instructions are not exposed through public discovery or driver charger details. Hosts can view their own listing fields; drivers can retrieve access details only through the booking access route.

Drivers may retrieve exact address, exact coordinates, and access instructions only through the booking access route, and only for their own confirmed or completed booking. Other users and all pending, cancelled, or rejected bookings receive 404.

`GET /chargers/nearby` requires timezone-aware `start_time` and `end_time` query parameters. It reads only `chargers_public`, applies hard compatibility filters before ranking, and never returns exact location or access details. A charger is shown as available only when a host slot fully covers that window and no pending or confirmed booking overlaps it. Ranking is explainable and uses `0.35 x distance + 0.25 x availability + 0.20 x price + 0.20 x power`, after each component is normalized to `[0, 1]`.

Booking estimates use the charger hourly rate, round duration up to the next 15-minute increment, and add a 10% simulated platform fee. Cancellation is free at least two hours before the start, costs 50% of the estimate closer to the start, and is rejected once the booking has started. Active booking conflicts are enforced by the database and returned as HTTP 409.

Charging sessions are simulated only. Session responses label energy as `simulated_energy_kwh`, cost as `simulated_cost`, and include `simulated: true`; the service does not claim to deliver real electricity or move real money. Simulated energy is calculated from charger power and the actual session duration.

Reviews can be created only by the booking's driver after the booking is completed, and each booking can have at most one review. Reports must identify exactly one booking or charger: booking reports require the booking driver, while charger-only reports require the charger host or a driver who has a booking for that charger. Reporters can view only their own reports.

Host earnings are simulated and include only completed bookings owned by the host. They use the booking estimate's base-cost share, excluding the 10% platform fee and cancellation fees. Earnings responses include `simulated: true`, a `simulated_earnings` value, an eligible booking count, and a note describing these exclusions.

Booking responses retain `estimated_cost` and `cancellation_fee` for compatibility and also expose `simulated: true`, `simulated_estimated_cost`, and `simulated_cancellation_fee`. Vehicle management is driver-only. Availability slots are host-owned, timezone-aware half-open windows; overlapping slots are rejected, and a slot cannot be deleted if doing so would leave an active booking uncovered.

Set `CORS_ORIGINS` to a comma-separated list of browser origins when needed. If unset or empty, the backend allows `http://localhost:8081` and `http://localhost:19006` for Expo web development. For Expo web testing on the LAN, include an origin such as `http://192.168.1.36:8081`. Native Expo requests do not use browser CORS.

## Test

```powershell
python -m pytest
```

Database ownership tests are skipped unless `TEST_DATABASE_URL` is set. It must point to a dedicated scratch database, never the production Supabase project. The tests create isolated schemas, apply the schema migrations within those schemas, and drop the schemas afterward.

```powershell
# Unit tests only; database tests are skipped
python -m pytest

# Include database ownership tests against a disposable scratch database
$env:TEST_DATABASE_URL = "postgresql://..."
python -m pytest
Remove-Item Env:TEST_DATABASE_URL
```
