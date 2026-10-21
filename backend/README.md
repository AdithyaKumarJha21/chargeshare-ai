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

Set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `DATABASE_URL` in `.env`. Do not add or use a Supabase JWT secret: access tokens are verified against the project's ES256 JWKS endpoint.

## Run

```powershell
uvicorn app.main:app --reload
```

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
- `POST /bookings` (authenticated driver; simulated booking)
- `GET /bookings/mine` (authenticated driver)
- `POST /bookings/{id}/cancel` (booking driver)
- `GET /host/bookings` (authenticated host)
- `POST /host/bookings/{id}/accept` and `/reject` (booking host)
- `POST /bookings/{id}/session/start` (booking driver; simulated session)
- `POST /bookings/{id}/session/finish` (booking driver or charger host; simulated session)
- `GET /bookings/{id}/session` (booking driver or charger host)

There is intentionally no unauthenticated public charger listing endpoint. A charger's exact address, exact coordinates, and access instructions are only returned to its owning host.

`GET /chargers/nearby` requires timezone-aware `start_time` and `end_time` query parameters. It reads only `chargers_public`, applies hard compatibility filters before ranking, and never returns exact location or access details. A charger is shown as available only when a host slot fully covers that window and no pending or confirmed booking overlaps it. Ranking is explainable and uses `0.35 x distance + 0.25 x availability + 0.20 x price + 0.20 x power`, after each component is normalized to `[0, 1]`.

Booking estimates use the charger hourly rate, round duration up to the next 15-minute increment, and add a 10% simulated platform fee. Cancellation is free at least two hours before the start, costs 50% of the estimate closer to the start, and is rejected once the booking has started. Active booking conflicts are enforced by the database and returned as HTTP 409.

Charging sessions are simulated only. Session responses label energy as `simulated_energy_kwh`, cost as `simulated_cost`, and include `simulated: true`; the service does not claim to deliver real electricity or move real money. Simulated energy is calculated from charger power and the actual session duration.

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
