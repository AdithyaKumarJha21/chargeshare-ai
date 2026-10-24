# ChargeShare AI

ChargeShare AI is a peer-to-peer EV charging marketplace prototype where hosts list private chargers and drivers search, book, and use simulated charging sessions. Charging, energy usage, payments, and host earnings are simulated: no real electricity is delivered and no real payment is made. Verification labels describe host-submitted or workflow metadata only; they are not electrical-safety checks, legal-compliance claims, or certifications.

## Stack

- **Frontend:** Expo, React Native, and TypeScript
- **Backend:** FastAPI, Pydantic, and psycopg
- **Data and authentication:** Supabase Postgres, Supabase Auth with ES256 JWT verification through JWKS, and PostgreSQL Row Level Security (RLS)

## Repository layout

- [`backend/`](./backend/) - FastAPI service and backend tests
- [`frontend/`](./frontend/) - Expo Router React Native application
- [`supabase/`](./supabase/) - schema migrations and database documentation
- [`docs/`](./docs/) - project checklists and supporting documentation
- [`PROJECT_CONTEXT.md`](./PROJECT_CONTEXT.md) - product, privacy, simulation, and implementation rules

## Quick start

Follow the setup instructions in [`backend/README.md`](./backend/README.md) and [`frontend/README.md`](./frontend/README.md). Configuration values belong in local environment files; do not commit credentials or server-side keys.

## Phase status

| Phase | Status | Summary |
|---|---|---|
| 0 | Complete | Established the simulation-only project foundation and repository conventions. |
| 1 | Complete | Added backend health, authentication, profiles, and role management. |
| 2 | Complete | Added Supabase schema, migrations, RLS, and database-backed ownership rules. |
| 3 | Complete | Added charger listings, public discovery fields, availability slots, and privacy boundaries. |
| 4 | Complete | Added driver search, compatibility filtering, availability-aware ranking, and charger details. |
| 5 | Complete | Added vehicles, booking creation, slot containment, overlap protection, pricing, cancellation, and status rules. |
| 6 | Complete | Added simulated charging sessions and confirmed-booking access details. |
| 7 | Complete | Added driver booking, session, navigation, and scrolling experiences. |
| 8 | Complete | Added host charger, availability, booking-request, dashboard, and simulated-earnings screens. |
| 9 | Complete | Added role switching, host/driver navigation, and supporting frontend helpers and tests. |
| 10 | Complete | Added trust and safety labels, reporting, reviews, and privacy regression coverage. |
| 11 | Complete | Completed the end-to-end prototype pass, including duplicate-review handling and report-subject validation. |

## Checks

Frontend:

```powershell
Set-Location frontend
npx tsc --noEmit
npm test
```

Backend:

```powershell
Set-Location backend
python -m pytest
```

Database ownership tests require a dedicated disposable `TEST_DATABASE_URL`; otherwise they are skipped. Never use production Supabase data for tests.
