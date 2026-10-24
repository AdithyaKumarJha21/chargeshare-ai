# ChargeShare AI demo script

Use the disposable/demo Supabase project only. Never use production credentials, customer data, or a production database for this walkthrough.

## Setup

Prepare three accounts by role:

- **Driver-only:** `is_driver = true`, `is_host = false`
- **Host-only:** `is_host = true`, `is_driver = false`
- **Dual-role:** `is_driver = true`, `is_host = true`

During the demo, create a fresh charger and a fresh availability slot. Do not depend on leftover listings, slots, bookings, reports, or reviews.

## Pre-demo reset

Use read-only SQL in the disposable/demo database to check that the planned charger and demo window are clear. Replace placeholders locally; do not paste real IDs or connection strings into this document.

```sql
select id, status, start_time, end_time
from public.bookings
where charger_id = '<DEMO_CHARGER_ID>'
  and status in ('pending', 'confirmed')
  and start_time < '<DEMO_END_TIME_WITH_TIMEZONE>'
  and end_time > '<DEMO_START_TIME_WITH_TIMEZONE>';

select id, reporter_id, booking_id, charger_id, status
from public.reports
where booking_id = '<DEMO_BOOKING_ID>'
   or charger_id = '<DEMO_CHARGER_ID>';
```

**Expected:** no active booking overlaps the demo window. Existing reports are known and intentionally excluded from the walkthrough, or the demo uses fresh IDs. Do not run `delete`, `update`, or migration statements as part of this reset.

## Demo steps

### Driver discovery and booking

1. Sign in as the **driver-only** account.
2. On the home screen, tap **Find chargers**.
3. Enter a timezone-aware start and end time fully inside the fresh host availability slot, then search.
   - **Expected:** the new charger appears with approximate public location data.
4. Open the charger.
   - **Expected:** the detail screen shows approximate location and a neutral verification label such as **Host-reported**, not a safety or certification claim.
5. Complete the vehicle form and tap **Book** or **Confirm booking**.
   - **Expected:** a simulated booking is created.
6. Open **My bookings**.
   - **Expected:** the new booking appears as pending and does not expose access details.

### Host listing and approval

1. Sign out and sign in as the **host-only** account.
2. Open **My chargers** and tap **Create charger**.
3. Enter the fresh charger details and submit the form.
4. Open the new charger and tap **Manage availability**.
5. Enter timezone-aware start and end times and tap **Add slot**.
   - **Expected:** the fresh slot is saved.
6. Open **Booking requests**.
7. Find the new request and tap **Accept**.
   - **Expected:** the booking becomes confirmed.
8. Open **Host dashboard**.
   - **Expected:** earnings are labeled simulated; only completed bookings count toward simulated earnings.

### Driver session, review, and reports

1. Sign in as the driver again and open **My bookings**.
2. Open the confirmed booking and tap **Open session**.
   - **Expected:** access details are available only after confirmation to this booking's driver.
3. Tap **Start session**, then tap **Finish session**.
   - **Expected:** the session completes with simulated energy and cost.
4. Return to **My bookings** and tap **Leave a review**.
   - **Expected:** the review is accepted for the completed booking.
5. Attempt **Leave a review** again for the same booking.
   - **Expected:** `A review already exists for this booking`.
6. Open the session screen and tap **Report this booking**. Submit a reason.
7. Tap **My reports**.
   - **Expected:** the booking report appears for the signed-in reporter.
8. Return to charger detail, tap **Report this charger**, and submit a reason.
   - **Expected:** the charger report appears in **My reports**.

## Talking points

- Charging, energy, payments, and earnings are simulated; no real electricity is delivered and no real payment is made.
- Search and charger detail expose approximate public location, not the exact address or exact coordinates.
- Exact address, exact coordinates, and access instructions appear only for the authorized driver after booking confirmation.
- Host earnings count completed bookings only and are labeled simulated.
- Backend SQL queries and database policies enforce ownership; frontend checks are not the sole protection.
- Verification labels are host-submitted or workflow metadata, not electrical-safety checks or certification.
- Duplicate reviews show `A review already exists for this booking`; overlapping active bookings show `This time overlaps an existing booking`.

## Known limits

This prototype does not deliver real electricity, process real payments, control chargers, or certify electrical safety, legal compliance, or charger condition.

## Troubleshooting

- "No chargers found": pending or confirmed bookings overlap the window, the window is not timezone-aware or inside the slot, or the search coordinates are not near the charger; clear the conflict and use a timezone-aware window inside the slot with coordinates near the charger.
- "Open session" missing: the booking is not confirmed or completed; have the host accept it or finish the session.
- "A review already exists for this booking": this is the expected duplicate-review response, not a bug.
- "This time overlaps an existing booking": this is the expected conflict response; choose another slot.
- "Exactly one report subject is required": the report must target either a booking or a charger, not both.
