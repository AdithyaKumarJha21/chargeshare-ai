# ChargeShare AI deployment guide

This guide prepares the simulation-only prototype for deployment. It does not deliver real electricity, process real payments, or control chargers.

## Backend

Install the pinned runtime dependencies from `backend/`:

```powershell
pip install -r requirements.txt
```

Start the FastAPI application with the platform-provided port:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Use `--port 8000` for local development when no platform port is supplied. Use `--reload` only for development.

Set these environment variable names in the backend host configuration:

- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `DATABASE_URL`
- `CORS_ORIGINS`

Do not commit environment values. Set `CORS_ORIGINS` to the deployed Expo web origin, such as `https://app.example.com`. Native Expo apps do not use browser CORS.

Configure the host health check to call:

```text
GET /health
```

The endpoint returns a non-sensitive `{"status": "ok"}` response.

## Database

Apply these migrations once, in order, to the intended production database:

1. `0001_initial_schema.sql`
2. `0002_profile_trigger.sql`
3. `0003_booking_cancellation.sql`
4. `0004_session_policies.sql`
5. `0005_report_subject_constraint.sql`

Never point `TEST_DATABASE_URL` at the production database. Database tests require a dedicated disposable scratch database.

## Frontend

Set these frontend environment variable names:

- `EXPO_PUBLIC_API_URL` - the deployed HTTPS backend URL
- `EXPO_PUBLIC_SUPABASE_URL` - publishable Supabase project URL
- `EXPO_PUBLIC_SUPABASE_ANON_KEY` - publishable Supabase anon key

Do not put database credentials or server-side keys in frontend configuration. The native identifiers are configured in `frontend/app.json`.

For a lightweight demo, run the Expo app in Expo Go on a phone and configure `EXPO_PUBLIC_API_URL` to the hosted backend URL. Ensure the backend allows the deployed Expo web origin when using Expo web.

## Rollback

For an application-only rollback, redeploy the previous backend revision. Migrations are forward-only; do not roll back database schema changes without a reviewed migration plan and a verified backup.

## Deployment checklist

- [ ] Build the backend with `requirements.txt`.
- [ ] Set all backend environment variables in the hosting platform.
- [ ] Set the platform `PORT`.
- [ ] Configure production `CORS_ORIGINS`.
- [ ] Apply migrations 0001 through 0005 once, in order.
- [ ] Configure the `/health` host health check.
- [ ] Deploy the backend and verify `GET /health`.
- [ ] Set the frontend deployed HTTPS API URL and publishable Supabase values.
- [ ] Build or run the frontend with the configured native identifiers.
- [ ] Verify sign-in, driver search, host booking acceptance, simulated session flow, reports, reviews, and privacy behavior.
- [ ] Keep production credentials and data out of test runs and demos.
