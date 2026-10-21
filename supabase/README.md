# Supabase schema

`migrations/0001_initial_schema.sql` creates the ChargeShare AI prototype schema. All charging, estimated energy, and cost data are simulated; the schema does not record delivery of real electricity or movement of real money.

## Tables

- `profiles` extends Supabase Auth users with display/contact information and the `is_host` / `is_driver` role flags. A user must have at least one role, and may have both.
- `vehicles` stores a driver's vehicle model and connector type.
- `chargers` stores a host's charger listing. It separates approximate public coordinates from private address and exact coordinates. `verification_status` is workflow metadata only and must not be presented as proof of electrical safety, certification, or legal compliance.
- `availability_slots` stores host-offered half-open UTC windows (`[start_time, end_time)`).
- `bookings` stores simulated charging reservations with their driver, charger, vehicle, half-open UTC window, status, and simulated estimated cost.
- `charging_sessions` stores at most one simulated session per booking, including simulated estimated energy.
- `reviews` stores at most one review per booking. Only the booking's driver may create it, and only after the booking is `completed`.
- `reports` stores user reports about a charger and/or booking; every report must target at least one of them.

## Booking overlap protection

The `bookings_no_active_overlap` GiST exclusion constraint rejects intersecting half-open time ranges for the same charger when either booking is `pending` or `confirmed`. Adjacent bookings are permitted: one may end at exactly the instant another begins.

This is enforced in PostgreSQL rather than only in the app because concurrent requests can otherwise both pass an application-side availability check before either reservation is saved. The database constraint makes the invariant atomic for every writer, including future clients and administrative tools.

## Verification status

`verification_status` is host-submitted workflow metadata only. It must never be displayed as an electrical safety, legal compliance, or charger certification claim.

## RLS summary

Row Level Security is enabled on every table.

- Users can read and update only their own `profiles` row. Profile provisioning is performed by a trusted backend/service role.
- Drivers with `is_driver` can manage only their own vehicles and bookings. Booking writes also require the selected vehicle to belong to that driver.
- Hosts with `is_host` can manage only chargers they own and availability slots belonging to those chargers.
- A booking is readable by its driver and the associated charger's host.
- Simulated charging sessions and reviews are readable by a party to the associated booking; a driver can create a review only for their own completed booking.
- Users can read and create only their own reports. A booking report requires the caller to be that booking's driver. A charger-only report requires the caller to be the charger's host or a driver with a booking on that charger. Moderation updates are intentionally left to a trusted server/service role.
- Public discovery uses only `public.chargers_public`, which exposes active charger fields suitable for discovery and omits `private_address`, exact coordinates, and `access_instructions`. Direct base-table access remains restricted by RLS.

The backend must still validate business rules such as offered-slot coverage and permitted booking state transitions. The database remains the final enforcement point for authorization through RLS and for active booking conflicts through the exclusion constraint.
