# ChargeShare AI frontend

This Expo and TypeScript React Native app provides Supabase authentication, profile loading, driver and host role gates, dual-role workspace switching, charger discovery, bookings, simulated charging sessions, reporting, reviews, and host management. Charging, energy, payments, and earnings are simulated only.

## Setup

From `frontend/`:

```powershell
npm install
Copy-Item .env.example .env
npx expo start
```

Set these local environment variables in `.env`:

- `EXPO_PUBLIC_SUPABASE_URL`
- `EXPO_PUBLIC_SUPABASE_ANON_KEY`
- `EXPO_PUBLIC_API_URL`

Only the Supabase publishable/anon key is permitted in frontend configuration. Never put a database credential or server-side key in frontend configuration.

When using a phone, set `EXPO_PUBLIC_API_URL` to the backend computer's Wi-Fi/LAN address, such as `http://192.168.1.36:8000`, rather than `localhost`. Start the backend with `--host 0.0.0.0`. For Expo web testing, include the web origin in the backend `CORS_ORIGINS`.

## Navigation

The app uses Expo Router. The root layout restores the Supabase session and loads `GET /profiles/me`. The index route then:

- shows driver navigation for driver-only profiles;
- shows host navigation for host-only profiles;
- shows a workspace switcher for profiles with both roles;
- shows a retry/profile message when the profile is missing or has neither role.

Driver navigation includes search, My bookings, and My reports. Host navigation includes My chargers, Booking requests, and Host dashboard. Driver and host route groups enforce their respective profile role gates.

## Privacy and simulation

Search and driver charger details expose approximate public coordinates only. Exact address, exact coordinates, and access instructions are rendered on the driver session screen only, after the backend confirms that the driver owns a confirmed or completed booking.

The UI labels simulated energy, cost, and earnings. Verification labels are neutral host-reported or workflow labels and do not claim electrical safety, legal compliance, or certification.

## Verification

```powershell
npx tsc --noEmit
npm test
```
