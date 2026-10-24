do $$
begin
  if exists (
    select 1
    from public.reports
    where (charger_id is null) = (booking_id is null)
  ) then
    raise exception
      'Cannot add reports exact-subject constraint: invalid existing report subjects found';
  end if;
end;
$$;

alter table public.reports
  drop constraint reports_has_subject;

alter table public.reports
  add constraint reports_has_exactly_one_subject
  check ((charger_id is not null) <> (booking_id is not null));
