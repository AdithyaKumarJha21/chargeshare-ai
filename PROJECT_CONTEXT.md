# ChargeShare AI - Project Context

## Purpose

ChargeShare AI is a resume prototype of a peer-to-peer EV charging marketplace. Private charger hosts can list idle chargers, and EV drivers can search for nearby chargers, receive ranked recommendations, book time slots, and run simulated charging sessions. It is not a production startup or live charging/payment platform.

## Technology stack

- Frontend: React Native, Expo, TypeScript
- Backend: Python, FastAPI, Pydantic
- Data and authentication: PostgreSQL through Supabase, including Supabase Auth and Row Level Security (RLS)
- Backend tests: Pytest
- Secrets and credentials: environment variables only; never commit credentials

## Required repository layout

- `backend/` - FastAPI backend and backend tests
- `frontend/` - React Native / Expo application
- `docs/` - project documentation
- `supabase/migrations/` - Supabase database migrations

## Non-negotiable product and implementation rules

1. **Simulation only.** Charging, energy usage, and payments are simulated. Label them as simulated in user-facing copy, APIs, tests, documentation, and any related UI. Never claim that real electricity was delivered or that real money moved.
2. **No verification claims.** Never claim that electrical safety, legal compliance, or charger certification has been verified.
3. **Backend and database enforcement.** Authorization and booking-conflict rules must be enforced by the backend and database; frontend validation may improve UX but is never the sole enforcement point.
4. **Address privacy.** A host's exact address must never be publicly exposed before a booking is confirmed.
5. **Matching order.** Apply hard-constraint filtering before weighted ranking. An incompatible charger must never be ranked above a compatible charger.
6. **Minimal dependencies.** Keep dependencies minimal. Do not add frameworks or services beyond the stated stack without first asking for approval.

## Working conventions for future sessions

- Treat this as a prototype: implement credible, clearly labeled simulations rather than integrations with real charging hardware or payment processors.
- Prefer explicit data models and backend/database constraints for security- and availability-sensitive behavior.
- Preserve privacy by separating public charger discovery data from exact booking-location data.
- Keep all configuration that may contain credentials in environment variables and document required variable names without values.

## Roles

Users have boolean `is_host` and `is_driver` flags on their profile; both may be true. Authorization checks use these flags together with ownership (for example, a host can edit only their own chargers).

## Time handling

All timestamps are stored as `timestamptz` in UTC. Convert times to the user's local timezone only in the frontend display layer. Bookings and availability slots use half-open intervals: `[start_time, end_time)`.
