-- ChargeShare AI prototype schema. Charging, energy, and payments are simulated.
-- All timestamptz values represent UTC instants; display conversion belongs in the frontend.

create extension if not exists btree_gist;

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  name text not null,
  phone text,
  is_host boolean not null default false,
  is_driver boolean not null default true,
  phone_verified boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint profiles_at_least_one_role check (is_host or is_driver)
);

create table public.vehicles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  vehicle_model text not null,
  connector_type text not null,
  created_at timestamptz not null default now(),
  constraint vehicles_connector_type_check
    check (connector_type in ('type1', 'type2', 'ccs2', 'chademo'))
);

create table public.chargers (
  id uuid primary key default gen_random_uuid(),
  host_id uuid not null references public.profiles(id) on delete cascade,
  title text not null,
  description text,
  public_latitude numeric(9,6) not null,
  public_longitude numeric(9,6) not null,
  private_address text not null,
  exact_latitude numeric(9,6) not null,
  exact_longitude numeric(9,6) not null,
  connector_type text not null,
  power_kw numeric(8,2) not null,
  price_per_hour numeric(10,2) not null,
  currency text not null default 'INR',
  status text not null default 'active',
  verification_status text not null default 'self_reported',
  access_instructions text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint chargers_public_latitude_range check (public_latitude between -90 and 90),
  constraint chargers_public_longitude_range check (public_longitude between -180 and 180),
  constraint chargers_exact_latitude_range check (exact_latitude between -90 and 90),
  constraint chargers_exact_longitude_range check (exact_longitude between -180 and 180),
  constraint chargers_connector_type_check
    check (connector_type in ('type1', 'type2', 'ccs2', 'chademo')),
  constraint chargers_power_kw_positive check (power_kw > 0),
  constraint chargers_price_per_hour_non_negative check (price_per_hour >= 0),
  constraint chargers_status_check check (status in ('active', 'inactive')),
  constraint chargers_verification_status_check
    check (verification_status in ('self_reported', 'under_review', 'verified'))
);

create table public.availability_slots (
  id uuid primary key default gen_random_uuid(),
  charger_id uuid not null references public.chargers(id) on delete cascade,
  start_time timestamptz not null,
  end_time timestamptz not null,
  created_at timestamptz not null default now(),
  constraint availability_slots_time_order check (end_time > start_time)
);

create table public.bookings (
  id uuid primary key default gen_random_uuid(),
  driver_id uuid not null references public.profiles(id) on delete restrict,
  charger_id uuid not null references public.chargers(id) on delete restrict,
  vehicle_id uuid not null references public.vehicles(id) on delete restrict,
  start_time timestamptz not null,
  end_time timestamptz not null,
  status text not null default 'pending',
  estimated_cost numeric(10,2) not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint bookings_time_order check (end_time > start_time),
  constraint bookings_status_check
    check (status in ('pending', 'confirmed', 'cancelled', 'completed', 'rejected')),
  constraint bookings_estimated_cost_non_negative check (estimated_cost >= 0),
  -- Pending and confirmed intervals are half-open: [start_time, end_time).
  -- This prevents two active bookings for the same charger from overlapping,
  -- while allowing one booking to end exactly when the next begins.
  constraint bookings_no_active_overlap exclude using gist (
    charger_id with =,
    tstzrange(start_time, end_time, '[)') with &&
  ) where (status in ('pending', 'confirmed'))
);

create table public.charging_sessions (
  id uuid primary key default gen_random_uuid(),
  booking_id uuid not null unique references public.bookings(id) on delete cascade,
  started_at timestamptz,
  ended_at timestamptz,
  estimated_energy_kwh numeric(10,3),
  session_status text not null default 'not_started',
  created_at timestamptz not null default now(),
  constraint charging_sessions_time_order
    check (ended_at is null or (started_at is not null and ended_at > started_at)),
  constraint charging_sessions_energy_non_negative
    check (estimated_energy_kwh is null or estimated_energy_kwh >= 0),
  constraint charging_sessions_status_check
    check (session_status in ('not_started', 'running', 'finished'))
);

create table public.reviews (
  id uuid primary key default gen_random_uuid(),
  booking_id uuid not null unique references public.bookings(id) on delete cascade,
  reviewer_id uuid not null references public.profiles(id) on delete cascade,
  rating integer not null,
  comment text,
  created_at timestamptz not null default now(),
  constraint reviews_rating_range check (rating between 1 and 5)
);

create table public.reports (
  id uuid primary key default gen_random_uuid(),
  reporter_id uuid not null references public.profiles(id) on delete cascade,
  charger_id uuid references public.chargers(id),
  booking_id uuid references public.bookings(id),
  reason text not null,
  status text not null default 'open',
  created_at timestamptz not null default now(),
  constraint reports_status_check check (status in ('open', 'reviewing', 'resolved')),
  constraint reports_has_subject check (charger_id is not null or booking_id is not null)
);

create index chargers_host_id_idx on public.chargers(host_id);
create index chargers_status_idx on public.chargers(status);
create index bookings_driver_id_idx on public.bookings(driver_id);
create index bookings_charger_id_start_time_idx on public.bookings(charger_id, start_time);
create index availability_slots_charger_id_start_time_idx
  on public.availability_slots(charger_id, start_time);

create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = public
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger profiles_set_updated_at
before update on public.profiles
for each row execute function public.set_updated_at();

create trigger chargers_set_updated_at
before update on public.chargers
for each row execute function public.set_updated_at();

create trigger bookings_set_updated_at
before update on public.bookings
for each row execute function public.set_updated_at();

alter table public.profiles enable row level security;
alter table public.vehicles enable row level security;
alter table public.chargers enable row level security;
alter table public.availability_slots enable row level security;
alter table public.bookings enable row level security;
alter table public.charging_sessions enable row level security;
alter table public.reviews enable row level security;
alter table public.reports enable row level security;

create policy profiles_select_own on public.profiles
for select to authenticated using (id = auth.uid());

create policy profiles_update_own on public.profiles
for update to authenticated using (id = auth.uid()) with check (id = auth.uid());

create policy vehicles_manage_own on public.vehicles
for all to authenticated
using (
  user_id = auth.uid()
  and exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_driver)
)
with check (
  user_id = auth.uid()
  and exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_driver)
);

create policy chargers_manage_own on public.chargers
for all to authenticated
using (
  host_id = auth.uid()
  and exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_host)
)
with check (
  host_id = auth.uid()
  and exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_host)
);

create policy availability_slots_manage_own_charger on public.availability_slots
for all to authenticated
using (
  exists (
    select 1 from public.chargers c
    join public.profiles p on p.id = auth.uid()
    where c.id = charger_id and c.host_id = auth.uid() and p.is_host
  )
)
with check (
  exists (
    select 1 from public.chargers c
    join public.profiles p on p.id = auth.uid()
    where c.id = charger_id and c.host_id = auth.uid() and p.is_host
  )
);

create policy bookings_driver_manage_own on public.bookings
for all to authenticated
using (
  driver_id = auth.uid()
  and exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_driver)
)
with check (
  driver_id = auth.uid()
  and exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_driver)
  and exists (select 1 from public.vehicles v where v.id = vehicle_id and v.user_id = auth.uid())
);

create policy bookings_host_read on public.bookings
for select to authenticated
using (
  exists (
    select 1 from public.chargers c
    join public.profiles p on p.id = auth.uid()
    where c.id = charger_id and c.host_id = auth.uid() and p.is_host
  )
);

create policy charging_sessions_read_booking_parties on public.charging_sessions
for select to authenticated
using (
  exists (select 1 from public.bookings b where b.id = booking_id)
);

create policy reviews_read_booking_parties on public.reviews
for select to authenticated
using (
  exists (select 1 from public.bookings b where b.id = booking_id)
);

create policy reviews_insert_own on public.reviews
for insert to authenticated
with check (
  reviewer_id = auth.uid()
  and exists (
    select 1 from public.bookings b
    where b.id = booking_id
      and b.driver_id = auth.uid()
      and b.status = 'completed'
  )
);

create policy reports_select_own on public.reports
for select to authenticated using (reporter_id = auth.uid());

create policy reports_insert_own on public.reports
for insert to authenticated
with check (
  reporter_id = auth.uid()
  and (
    (
      booking_id is not null
      and exists (
        select 1 from public.bookings b
        where b.id = booking_id and b.driver_id = auth.uid()
      )
    )
    or (
      booking_id is null
      and charger_id is not null
      and (
        exists (
          select 1 from public.chargers c
          where c.id = charger_id and c.host_id = auth.uid()
        )
        or exists (
          select 1 from public.bookings b
          where b.charger_id = charger_id and b.driver_id = auth.uid()
        )
      )
    )
  )
);

-- This view is intentionally the only public discovery surface. It omits exact
-- location, address, and access details; it exposes only active chargers.
-- verification_status is host-submitted workflow metadata only. It must never be displayed as an electrical safety, legal compliance, or charger certification claim.
create view public.chargers_public as
select
  id,
  title,
  description,
  public_latitude,
  public_longitude,
  connector_type,
  power_kw,
  price_per_hour,
  currency,
  verification_status,
  created_at,
  updated_at
from public.chargers
where status = 'active';

grant select on public.chargers_public to anon, authenticated;
