# ChargeShare AI end-to-end checklist

This checklist covers the simulation-only prototype. Use test accounts and test data. Never use production credentials or production customer data.

## Test accounts and roles

- [ ] Create a **driver-only** account with `is_driver = true` and `is_host = false`.
- [ ] Create a **host-only** account with `is_host = true` and `is_driver = false`.
- [ ] Create a **dual-role** account with both `is_driver = true` and `is_host = true`.
- **Expected:** driver-only users see driver navigation, host-only users see host navigation, and dual-role users can switch workspaces. A user without the required role is redirected from the protected route group.

## Driver flow

1. [ ] Sign up or sign in as the driver.
   - **Expected:** the profile loads and the driver home is available.
2. [ ] Open charger search and search with a timezone-aware `start_time` and `end_time`.
   - **Expected:** the request includes both times; results use public listing fields and approximate coordinates. Missing or naive times are rejected.
3. [ ] Open a compatible charger, select or create a vehicle, and book an available slot.
   - **Expected:** the booking is created with a simulated estimate. A conflicting active booking returns `This time overlaps an existing booking`.
4. [ ] Open My bookings.
   - **Expected:** the booking appears with its current status. Confirmed and completed bookings show **Open session**. Pending and confirmed bookings retain the existing cancellation rules.
5. [ ] Open the session for a confirmed booking.
   - **Expected:** the driver can load the booking session and access details are available only for the authorized confirmed booking.
6. [ ] Start and finish the simulated charging session.
   - **Expected:** the session reports simulated energy and simulated cost. No real electricity or payment is involved.
7. [ ] Return to My bookings after completion and choose **Leave a review**.
   - **Expected:** the review can be submitted only for a completed booking. A duplicate submission displays `A review already exists for this booking`.
8. [ ] From a loaded session screen, choose **Report this booking** and submit a reason.
   - **Expected:** a booking report is created with the booking subject, and it appears in My reports.
9. [ ] From driver charger detail, choose **Report this charger** and submit a reason.
   - **Expected:** a charger report is created with the charger subject, and it appears in My reports.
10. [ ] Check the session, charger detail, and search results.
    - **Expected:** exact address, exact coordinates, and access instructions appear only on the driver's authorized session screen after confirmation. Charger detail and search show approximate public coordinates only.

## Host flow

1. [ ] Sign up or switch to a host account.
   - **Expected:** host navigation shows My chargers, Booking requests, and Host dashboard.
2. [ ] Create a charger listing.
   - **Expected:** the listing is saved with host-owned fields and a simulated hourly price. Verification wording remains host-reported/workflow metadata and does not claim safety or certification.
3. [ ] Add an availability slot with timezone-aware `start_time` and `end_time`.
   - **Expected:** the slot is saved only when the end is after the start; overlapping host slots are rejected.
4. [ ] As the driver, create a booking that falls inside the host slot.
   - **Expected:** the request appears in the host booking requests.
5. [ ] As the host, accept the booking.
   - **Expected:** the booking becomes confirmed and the driver can access the confirmed-booking session flow.
6. [ ] Finish the booking's simulated session as the driver.
   - **Expected:** the booking becomes completed and simulated session values are labeled as simulated.
7. [ ] Open Host dashboard.
   - **Expected:** completed host bookings contribute to simulated earnings and `eligible_booking_count`; pending, rejected, and cancelled bookings do not.

## Privacy and authorization checks

- [ ] Search results show only `public_latitude` and `public_longitude` or their UI equivalent.
- [ ] Driver charger detail shows approximate public location only.
- [ ] Exact address, exact latitude/longitude, and access instructions are not shown on search, driver charger detail, or public discovery.
- [ ] Only the booking's driver can retrieve booking access details, and only for confirmed or completed bookings.
- [ ] A pending, cancelled, or rejected booking cannot expose access details.
- [ ] A host can manage only chargers and slots they own.
- [ ] My reports shows only reports belonging to the signed-in reporter.

## Error checks

- [ ] Submit a second review for the same completed booking.
  - **Expected:** `A review already exists for this booking`.
- [ ] Attempt a booking whose window overlaps an active pending or confirmed booking for the same charger.
  - **Expected:** `This time overlaps an existing booking`.
- [ ] Submit a report with neither a booking ID nor a charger ID, or with both.
  - **Expected:** the request is rejected with `Exactly one report subject is required`.

## Test-data reminder

Backend database ownership tests must use a dedicated disposable scratch database through `TEST_DATABASE_URL`. The test fixture creates isolated schemas, applies migrations, and drops those schemas afterward. Clear test accounts, listings, slots, bookings, reports, and reviews before any demo, and never point tests at the production Supabase database.
