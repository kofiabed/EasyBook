-- EasyBook schema. Apply with Supabase CLI or the SQL editor.
create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text not null check (length(trim(full_name)) between 2 and 120),
  email text not null unique,
  role text not null default 'customer' check (role in ('customer', 'admin')),
  created_at timestamptz not null default now()
);

create table if not exists public.company_settings (
  id integer primary key default 1 check (id = 1),
  company_name text not null default 'BeamTech Solutions',
  opening_time time not null default '09:00',
  closing_time time not null default '17:00',
  break_start time not null default '12:00',
  break_end time not null default '13:00',
  appointment_duration_minutes integer not null default 30 check (appointment_duration_minutes = 30),
  working_days integer[] not null default array[1,2,3,4,5]
);

insert into public.company_settings(id) values (1) on conflict (id) do nothing;

create table if not exists public.appointments (
  id uuid primary key default gen_random_uuid(),
  booking_reference text not null unique,
  customer_id uuid not null references public.profiles(id) on delete restrict,
  appointment_date date not null,
  start_time time not null,
  end_time time not null,
  purpose text not null check (length(trim(purpose)) between 1 and 120),
  notes text not null default '' check (length(notes) <= 1000),
  status text not null default 'confirmed' check (status in ('confirmed', 'cancelled', 'completed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (end_time = start_time + interval '30 minutes'),
  check (extract(isodow from appointment_date) between 1 and 5),
  check (start_time >= time '09:00' and end_time <= time '17:00'),
  check (extract(minute from start_time)::integer in (0, 30)),
  check (extract(second from start_time) = 0),
  check (not (start_time < time '13:00' and end_time > time '12:00'))
);

-- The database remains the final authority, including concurrent booking requests.
create unique index if not exists active_slot_unique
  on public.appointments (appointment_date, start_time)
  where status = 'confirmed';
create index if not exists appointments_customer_date_idx
  on public.appointments (customer_id, appointment_date desc);
create index if not exists appointments_status_date_idx
  on public.appointments (status, appointment_date, start_time);

create or replace function public.set_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists appointments_set_updated_at on public.appointments;
create trigger appointments_set_updated_at before update on public.appointments
for each row execute function public.set_updated_at();

create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles(id, full_name, email)
  values (new.id, coalesce(new.raw_user_meta_data ->> 'full_name', split_part(new.email, '@', 1)), lower(new.email));
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
for each row execute function public.handle_new_user();

create or replace function public.create_appointment(
  p_appointment_date date,
  p_start_time time,
  p_purpose text,
  p_notes text,
  p_customer_id uuid
)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare inserted public.appointments;
begin
  if auth.uid() is null or auth.uid() <> p_customer_id then
    raise exception 'not_authorized' using errcode = '42501';
  end if;
  if p_customer_id is null or p_appointment_date < current_date
    or extract(isodow from p_appointment_date) not between 1 and 5
    or p_start_time < time '09:00' or p_start_time >= time '17:00'
    or p_start_time >= time '12:00' and p_start_time < time '13:00' then
    raise exception 'invalid_appointment_slot' using errcode = '22023';
  end if;
  insert into public.appointments(booking_reference, customer_id, appointment_date, start_time, end_time, purpose, notes)
  values ('BK-' || to_char(current_date, 'YYYY') || '-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 8)), p_customer_id, p_appointment_date, p_start_time, p_start_time + interval '30 minutes', trim(p_purpose), coalesce(p_notes, ''))
  returning * into inserted;
  return to_jsonb(inserted);
end;
$$;

create or replace function public.reschedule_appointment(
  p_appointment_id uuid,
  p_customer_id uuid,
  p_appointment_date date,
  p_start_time time
)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare updated public.appointments;
begin
  if auth.uid() is null or auth.uid() <> p_customer_id then
    raise exception 'not_authorized' using errcode = '42501';
  end if;
  if p_appointment_date < current_date
    or extract(isodow from p_appointment_date) not between 1 and 5
    or p_start_time < time '09:00' or p_start_time >= time '17:00'
    or p_start_time >= time '12:00' and p_start_time < time '13:00' then
    raise exception 'invalid_appointment_slot' using errcode = '22023';
  end if;
  update public.appointments
  set appointment_date = p_appointment_date,
      start_time = p_start_time,
      end_time = p_start_time + interval '30 minutes'
  where id = p_appointment_id and customer_id = p_customer_id and status = 'confirmed'
  returning * into updated;
  if not found then return null; end if;
  return to_jsonb(updated);
end;
$$;

create or replace function public.cancel_appointment(p_appointment_id uuid)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare updated public.appointments;
begin
  if auth.uid() is null then
    raise exception 'not_authorized' using errcode = '42501';
  end if;
  update public.appointments
  set status = 'cancelled'
  where id = p_appointment_id
    and status = 'confirmed'
    and (customer_id = auth.uid() or public.current_user_is_admin())
  returning * into updated;
  if not found then return null; end if;
  return to_jsonb(updated);
end;
$$;

create or replace function public.complete_appointment(p_appointment_id uuid)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare updated public.appointments;
begin
  if auth.uid() is null or not public.current_user_is_admin() then
    raise exception 'not_authorized' using errcode = '42501';
  end if;
  update public.appointments
  set status = 'completed'
  where id = p_appointment_id and status = 'confirmed'
  returning * into updated;
  if not found then return null; end if;
  return to_jsonb(updated);
end;
$$;

create or replace function public.booked_slots_for_date(p_appointment_date date)
returns table(start_time time) language plpgsql stable security definer set search_path = '' as $$
begin
  if auth.uid() is null then
    raise exception 'not_authorized' using errcode = '42501';
  end if;
  return query
    select a.start_time from public.appointments a
    where a.appointment_date = p_appointment_date and a.status = 'confirmed';
end;
$$;

alter table public.profiles enable row level security;
alter table public.appointments enable row level security;
alter table public.company_settings enable row level security;

create or replace function public.current_user_is_admin()
returns boolean language sql stable security definer set search_path = '' as $$
  select exists(select 1 from public.profiles p where p.id = auth.uid() and p.role = 'admin');
$$;

drop policy if exists profiles_read_own_or_admin on public.profiles;
create policy profiles_read_own_or_admin on public.profiles for select to authenticated
using (id = auth.uid() or public.current_user_is_admin());

drop policy if exists appointments_read_own_or_admin on public.appointments;
create policy appointments_read_own_or_admin on public.appointments for select to authenticated
using (customer_id = auth.uid() or public.current_user_is_admin());

drop policy if exists settings_read_authenticated on public.company_settings;
create policy settings_read_authenticated on public.company_settings for select to authenticated using (true);

revoke all on function public.create_appointment(date,time,text,text,uuid) from public, anon;
revoke all on function public.reschedule_appointment(uuid,uuid,date,time) from public, anon;
revoke all on function public.cancel_appointment(uuid) from public, anon;
revoke all on function public.complete_appointment(uuid) from public, anon;
revoke all on function public.booked_slots_for_date(date) from public, anon;
grant execute on function public.create_appointment(date,time,text,text,uuid) to authenticated;
grant execute on function public.reschedule_appointment(uuid,uuid,date,time) to authenticated;
grant execute on function public.cancel_appointment(uuid) to authenticated;
grant execute on function public.complete_appointment(uuid) to authenticated;
grant execute on function public.booked_slots_for_date(date) to authenticated;
grant select on public.profiles, public.appointments, public.company_settings to authenticated;
grant all on public.profiles, public.appointments, public.company_settings to service_role;
