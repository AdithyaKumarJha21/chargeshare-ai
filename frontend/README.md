# ChargeShare AI frontend

This Expo + TypeScript app currently provides Supabase Auth, profile loading, role-based placeholder navigation, and simulation labeling. Booking, charger search, and host-management screens will be added in a later phase.

## Setup

From `frontend/`:

```powershell
npm install
Copy-Item .env.example .env
npx expo start
```

Set these environment variables in `.env`:

- `EXPO_PUBLIC_SUPABASE_URL`
- `EXPO_PUBLIC_SUPABASE_ANON_KEY`
- `EXPO_PUBLIC_API_URL`

Only the Supabase publishable/anon key is allowed in the frontend. Never put a database credential or server-side key in frontend configuration.

When using a phone, set `EXPO_PUBLIC_API_URL` to the backend computer's Wi-Fi/LAN address, such as `http://192.168.1.36:8000`, not `localhost`. Start the backend with its host bound to `0.0.0.0`, and ensure the Expo web origin is included in the backend `CORS_ORIGINS` when testing in a browser.

## Navigation

The app uses a small in-app role router rather than Expo Router or React Navigation for this initial auth-only phase. After login it loads `GET /profiles/me`:

- driver-only profiles see the driver placeholder
- host-only profiles see the host placeholder
- profiles with both roles see a role switcher
- profiles with neither role or a profile that is not ready see a retry message

Every placeholder home includes the simulation banner:

> Simulated. No real electricity is delivered and no real payment is made.

## Verification

Jest is intentionally not added to keep the Expo dependency set minimal. `tests/smoke-tests.ts` contains plain TypeScript assertions for the banner text; the API client's typed error and authorization contract are verified by TypeScript compilation and code review. Run:

```powershell
npx tsc --noEmit
```
