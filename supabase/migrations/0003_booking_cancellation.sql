alter table public.bookings
  add column cancellation_fee numeric(10,2) not null default 0;

alter table public.bookings
  add constraint bookings_cancellation_fee_non_negative
  check (cancellation_fee >= 0);
