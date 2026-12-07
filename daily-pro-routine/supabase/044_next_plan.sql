-- Your next session (7 Dec 2026). After every routine the app builds the next one (two answers + the Personal Plan logic,
-- on the device, never counted against the Personal Plan limit). The player picks a time; the Discord bot sends the plan then.
-- One row per player (the newest plan). The DM goes through the cup reminder queue: a 'next:plan' row in cup_reminders with
-- starts_at = time + 45 min (that queue sends 45 min before starts_at), handled in the edge function `cups`.

create table if not exists public.next_plans (
  user_id uuid primary key references auth.users (id) on delete cascade,
  for_day date not null,
  at_time timestamptz,
  plan jsonb not null check (jsonb_typeof(plan) = 'object' and pg_column_size(plan) <= 8000),
  updated_at timestamptz not null default now()
);
alter table public.next_plans enable row level security;
drop policy if exists next_plans_read on public.next_plans;
create policy next_plans_read on public.next_plans for select to authenticated using (user_id = auth.uid());
revoke insert, update, delete on public.next_plans from anon, authenticated;
grant select on public.next_plans to authenticated;

-- Save the next plan; p_at (optional) = when the Discord DM should come (between now and 3 days ahead).
create or replace function public.next_plan_set(p_for date, p_at timestamptz, p_plan jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); n int;
begin
  if me is null then return jsonb_build_object('error', 'sign_in'); end if;
  if p_for is null or p_for < current_date - 1 or p_for > current_date + 3 then return jsonb_build_object('error', 'day'); end if;
  if p_at is not null and (p_at < now() - interval '5 minutes' or p_at > now() + interval '3 days') then return jsonb_build_object('error', 'time'); end if;
  if p_plan is null or jsonb_typeof(p_plan) <> 'object' or jsonb_typeof(p_plan->'sets') <> 'array' then return jsonb_build_object('error', 'plan'); end if;
  n := jsonb_array_length(p_plan->'sets');
  if n < 1 or n > 20 or pg_column_size(p_plan) > 8000 then return jsonb_build_object('error', 'plan'); end if;
  insert into public.next_plans (user_id, for_day, at_time, plan, updated_at) values (me, p_for, p_at, p_plan, now())
  on conflict (user_id) do update set for_day = excluded.for_day, at_time = excluded.at_time, plan = excluded.plan, updated_at = now();
  if p_at is null then
    delete from public.cup_reminders where user_id = me and window_id = 'next:plan' and sent_at is null;
    return jsonb_build_object('ok', true);
  end if;
  if not exists (select 1 from public.profiles where id = me and discord_id is not null) then return jsonb_build_object('ok', true, 'dm', false); end if;
  insert into public.cup_reminders (user_id, window_id, name, starts_at) values (me, 'next:plan', 'Your Repline plan', p_at + interval '45 minutes')
  on conflict (user_id, window_id) do update set starts_at = excluded.starts_at, name = excluded.name, sent_at = null;
  return jsonb_build_object('ok', true, 'dm', true, 'joined', (select discord_joined_at is not null from public.profiles where id = me));
end $$;
revoke all on function public.next_plan_set(date, timestamptz, jsonb) from public, anon;
grant execute on function public.next_plan_set(date, timestamptz, jsonb) to authenticated;

-- The newest plan (not older than yesterday), for another device or the link in the DM.
create or replace function public.next_plan_get()
returns jsonb language sql stable security definer set search_path = public as $$
  select n.plan || jsonb_build_object('for', n.for_day, 'at_ts', n.at_time)
  from public.next_plans n where n.user_id = auth.uid() and n.for_day >= current_date - 1;
$$;
revoke all on function public.next_plan_get() from public, anon;
grant execute on function public.next_plan_get() to authenticated;

-- The player started the plan: mark it done and drop its DM if it hasn't gone out yet.
create or replace function public.next_plan_done(p_made bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid();
begin
  if me is null then return jsonb_build_object('error', 'sign_in'); end if;
  update public.next_plans set plan = plan || jsonb_build_object('done', true)
  where user_id = me and (plan->>'made') = p_made::text;
  if found then delete from public.cup_reminders where user_id = me and window_id = 'next:plan' and sent_at is null; end if;
  return jsonb_build_object('ok', true);
end $$;
revoke all on function public.next_plan_done(bigint) from public, anon;
grant execute on function public.next_plan_done(bigint) to authenticated;
