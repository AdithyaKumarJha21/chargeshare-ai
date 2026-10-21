alter table public.charging_sessions enable row level security;

drop policy if exists charging_sessions_read_booking_parties
on public.charging_sessions;

create policy charging_sessions_read_booking_parties on public.charging_sessions
for select to authenticated
using (
  exists (
    select 1
    from public.bookings b
    join public.chargers c on c.id = b.charger_id
    where b.id = booking_id
      and (b.driver_id = auth.uid() or c.host_id = auth.uid())
  )
);
