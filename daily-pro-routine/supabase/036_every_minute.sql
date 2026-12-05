-- Every real minute counts (owner, 5 Dec 2026).
--  * One mode: skip, go back, end any time. Every routine is a server run.
--  * Leaderboard minutes = the minutes the player really played (per-set timers on the device),
--    capped by the real time the server saw: from run start to finish, or to the last heartbeat (run_beat, every 60 s).
--  * training_days.played = what the device reported (sum of by_type), never clamped: the full playtime for the TV
--    and, for days before the new rule, for ranks.
--  * Ranks by total playtime, XP, rank rewards (plan days, added after the launch month).

create or replace function public.new_rule_since() returns date language sql immutable set search_path = '' as $$ select date '2026-12-05' $$;
revoke all on function public.new_rule_since() from public, anon;

alter table public.routine_runs add column if not exists beat_at timestamptz;

create or replace function public.jsonb_num_sum(j jsonb) returns integer language sql immutable set search_path = '' as $$
  select coalesce(sum(case when jsonb_typeof(v) = 'number' then (v #>> '{}')::numeric else 0 end), 0)::int
  from jsonb_each(case when jsonb_typeof(j) = 'object' then j else '{}'::jsonb end) as e(k, v);
$$;
alter table public.training_days add column if not exists played integer
  generated always as (least(1440, greatest(0, public.jsonb_num_sum(by_type)))) stored;

-- heartbeat while a set runs (the app sends it every 60 s)
create or replace function public.run_beat(run_id bigint)
returns boolean language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); n int;
begin
  if me is null then return false; end if;
  update public.routine_runs set beat_at = now()
   where id = run_id and user_id = me and finished_at is null
     and (beat_at is null or beat_at < now() - interval '20 seconds')
     and started_at > now() - make_interval(mins => planned_min + 60);
  get diagnostics n = row_count;
  return n > 0;
end; $$;
revoke all on function public.run_beat(bigint) from public, anon;
grant execute on function public.run_beat(bigint) to authenticated;

-- minutes the server can confirm for one player and day
create or replace function public.server_minutes(uid uuid, d date)
returns integer language sql stable security definer set search_path = '' as $$
  select coalesce(sum(least(planned_min + 30,
           extract(epoch from (coalesce(finished_at, least(now(), coalesce(beat_at, started_at) + interval '90 seconds')) - started_at)) / 60)), 0)::int
  from public.routine_runs where user_id = uid and day = d;
$$;
revoke all on function public.server_minutes(uuid, date) from public, anon, authenticated;

create or replace function public.clamp_training_day()
returns trigger language plpgsql security definer set search_path to ''
as $$
declare cnt integer; mins integer;
begin
  if new.day < public.runs_since() then
    if tg_op = 'INSERT' then
      new.routines := 0; new.minutes := 0;
    else
      new.routines := least(coalesce(new.routines, 0), coalesce(old.routines, 0));
      new.minutes := least(coalesce(new.minutes, 0), coalesce(old.minutes, 0));
    end if;
    return new;
  end if;
  select count(*) filter (where counted) into cnt from public.routine_runs where user_id = new.user_id and day = new.day;
  if new.day >= public.new_rule_since() then
    mins := public.server_minutes(new.user_id, new.day);
  else
    select coalesce(sum(least(planned_min + 30, extract(epoch from (coalesce(finished_at, now()) - started_at)) / 60))
                    filter (where counted or (finished_at is null and started_at > now() - make_interval(mins => planned_min + 30))), 0)::int
      into mins from public.routine_runs where user_id = new.user_id and day = new.day;
  end if;
  new.routines := least(coalesce(new.routines, 0), cnt);
  new.minutes := least(coalesce(new.minutes, 0), mins, 720);
  return new;
end; $$;

-- a finished run (whole routine or not) closes the run; "counted" now means "whole routine played"
create or replace function public.run_finish(run_id bigint, detect_on boolean, game_s integer, need_s integer)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid();
  r public.routine_runs;
  real_s integer; plan_s integer; g integer; n integer; t_ok boolean; g_ok boolean; ok boolean; ver boolean; why text; cnt integer;
begin
  if me is null then return jsonb_build_object('error', 'signed_out'); end if;
  select * into r from public.routine_runs where id = run_id and user_id = me for update;
  if not found then return jsonb_build_object('error', 'no_run'); end if;
  if r.finished_at is not null then
    return jsonb_build_object('counted', r.counted, 'verified', r.verified, 'reason', r.reason, 'real_sec', extract(epoch from r.finished_at - r.started_at)::int,
      'planned_sec', r.planned_min * 60, 'game_sec', r.game_sec, 'need_sec', r.need_sec, 'again', true);
  end if;
  real_s := extract(epoch from now() - r.started_at)::int;
  plan_s := r.planned_min * 60;
  n := greatest(0, least(coalesce(need_s, 0), plan_s, real_s));
  g := greatest(0, least(coalesce(game_s, 0), n));
  t_ok := real_s >= plan_s * 0.95 - 30;
  g_ok := r.source <> 'win' or not coalesce(detect_on, false) or n = 0 or g >= n * 0.8;
  ok := t_ok and g_ok;
  ver := g_ok and r.source = 'win' and coalesce(detect_on, false) and n > 0;
  why := case when not t_ok then 'part' when not g_ok then 'no_game' end;
  update public.routine_runs set finished_at = now(), detect = coalesce(detect_on, false), game_sec = g, need_sec = n, counted = ok, verified = ver, reason = why
  where id = r.id;
  if ok then
    select count(*) into cnt from public.routine_runs where user_id = me and day = r.day and counted;
    insert into public.training_days (user_id, day, routines) values (me, r.day, cnt)
    on conflict (user_id, day) do update set routines = greatest(public.training_days.routines, excluded.routines);
  end if;
  return jsonb_build_object('counted', ok, 'verified', ver, 'reason', why, 'real_sec', real_s, 'planned_sec', plan_s, 'game_sec', g, 'need_sec', n,
    'server_min', public.server_minutes(me, r.day));
end; $$;
-- older apps call run_save when they end early: same as finishing now
create or replace function public.run_save(run_id bigint, detect_on boolean, game_s integer, need_s integer)
returns jsonb language sql security definer set search_path = '' as $$ select public.run_finish(run_id, detect_on, game_s, need_s) $$;
revoke all on function public.run_save(bigint, boolean, integer, integer) from public, anon;
grant execute on function public.run_save(bigint, boolean, integer, integer) to authenticated;

-- ---------- total playtime, ranks, XP ----------
-- before the new rule: what the device reported; from then on: the server-checked minutes
create or replace function public.life_minutes(uid uuid)
returns integer language sql stable security definer set search_path = '' as $$
  select coalesce(sum(case when day < public.new_rule_since() then greatest(played, minutes) else minutes end), 0)::int
  from public.training_days where user_id = uid;
$$;
revoke all on function public.life_minutes(uuid) from public, anon, authenticated;

create or replace function public.rank_of(m integer) returns text language sql immutable set search_path = '' as $$
  select case when m >= 18000 then 'Elite' when m >= 7200 then 'Pro' when m >= 3000 then 'Semi-Pro'
              when m >= 1200 then 'Contender' when m >= 300 then 'Grinder' else 'Rookie' end;
$$;
grant execute on function public.rank_of(integer) to authenticated, anon;

create or replace function public.my_progress()
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare me uuid := auth.uid(); life int; full_runs int; days int;
begin
  if me is null then return null; end if;
  life := public.life_minutes(me);
  select count(*) into full_runs from public.routine_runs where user_id = me and counted;
  select count(*) into days from public.training_days where user_id = me and (minutes > 0 or (day < public.new_rule_since() and played > 0));
  return jsonb_build_object('life_min', life, 'full_runs', full_runs, 'days', days, 'rank', public.rank_of(life),
    'xp', life * 10 + full_runs * 100 + days * 50 + case when days > 0 then 300 else 0 end);
end; $$;
revoke all on function public.my_progress() from public, anon;
grant execute on function public.my_progress() to authenticated;

-- plan days from a rank start after the launch month (everyone is Pro until then)
create or replace function public.grant_plan_later(uid uuid, new_plan text, days integer)
returns void language sql security definer set search_path = '' as $$
  update public.profiles set
    bonus_plan = case when new_plan = 'pro' or (bonus_plan = 'pro' and bonus_until > now()) then 'pro' else 'standard' end,
    bonus_until = greatest(coalesce(bonus_until, now()), now(), timestamptz '2026-12-13 00:00:00+01') + make_interval(days => days)
  where id = uid;
$$;
revoke all on function public.grant_plan_later(uuid, text, integer) from public, anon, authenticated;

create or replace function public.claim_rewards()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid();
  today date := (now() at time zone 'Europe/Berlin')::date;
  w0 date := date_trunc('week', today)::date - 7;
  m0 date := (date_trunc('month', today) - interval '1 month')::date;
  m1 date := date_trunc('month', today)::date;
  rk bigint; q int; have int; out jsonb := '[]'::jsonb; n int; life int; lv record;
begin
  if me is null then return out; end if;
  rk := public.period_rank(me, w0, w0 + 7);
  if rk is not null and rk <= 3 then
    insert into public.rewards values (me, 'weekly_top3', w0::text) on conflict do nothing;
    get diagnostics n = row_count;
    if n > 0 then out := out || jsonb_build_object('kind', 'weekly_top3', 'rank', rk); end if;
  end if;
  rk := public.period_rank(me, m0, m1);
  if rk is not null and rk <= 10 then
    insert into public.rewards values (me, 'monthly', m0::text) on conflict do nothing;
    get diagnostics n = row_count;
    if n > 0 then
      if rk = 1 then perform public.grant_plan(me, 'pro', 90);
      elsif rk <= 3 then perform public.grant_plan(me, 'pro', 30);
      else perform public.grant_plan(me, 'standard', 30); end if;
      out := out || jsonb_build_object('kind', 'monthly', 'rank', rk);
    end if;
  end if;
  select count(*) into q from public.referral_signups s
    where s.referrer_id = me and (select count(*) from public.training_days t where t.user_id = s.referred_id and t.routines > 0) >= 3;
  select count(*) into have from public.rewards where user_id = me and kind = 'invite';
  while have < q / 3 loop
    have := have + 1;
    insert into public.rewards values (me, 'invite', have::text) on conflict do nothing;
    perform public.grant_plan(me, 'standard', 30);
    out := out || jsonb_build_object('kind', 'invite', 'count', have);
  end loop;
  -- rank rewards (once per rank)
  life := public.life_minutes(me);
  for lv in select * from (values ('Grinder', 300, 'standard', 3), ('Contender', 1200, 'standard', 7), ('Semi-Pro', 3000, 'pro', 7),
                                  ('Pro', 7200, 'pro', 30), ('Elite', 18000, 'pro', 90)) v(name, need, plan, days) where life >= v.need loop
    insert into public.rewards values (me, 'rank', lv.name) on conflict do nothing;
    get diagnostics n = row_count;
    if n > 0 then
      perform public.grant_plan_later(me, lv.plan, lv.days);
      out := out || jsonb_build_object('kind', 'rank', 'rank_name', lv.name, 'plan', lv.plan, 'days', lv.days);
    end if;
  end loop;
  return out;
end; $$;

-- ---------- leaderboard: rank name and total playtime next to every player ----------
drop function if exists public.leaderboard(text, boolean);
create function public.leaderboard(period text, friends_only boolean default false)
returns table(rank bigint, user_id uuid, username text, avatar_url text, points bigint, streak integer, is_me boolean, training_now boolean,
              total bigint, title text, name_color text, verified boolean, life bigint)
language sql stable security definer set search_path to '' as $$
  with today as (select (now() at time zone 'Europe/Berlin')::date as d),
  bounds as (
    select case period when 'month' then date_trunc('month', (select d from today))::date
                       else date_trunc('week', (select d from today))::date end as d0
  ),
  players as (
    select p.id, p.username, p.avatar_url from public.profiles p
    where case when friends_only then p.id = auth.uid() or public.is_friend(auth.uid(), p.id) else true end
  ),
  mins as (
    select t.user_id, sum(t.minutes)::bigint as m from public.training_days t
    where t.day >= (select d0 from bounds) group by t.user_id
  ),
  life as (
    select t.user_id, sum(case when t.day < public.new_rule_since() then greatest(t.played, t.minutes) else t.minutes end)::bigint as l
    from public.training_days t group by t.user_id
  ),
  ver as (
    select distinct rr.user_id from public.routine_runs rr
    where rr.verified and rr.day >= (select d0 from bounds)
  ),
  board as (
    select pl.id, pl.username, pl.avatar_url, coalesce(mins.m, 0) as points, 0 as streak, (ver.user_id is not null) as verified, coalesce(life.l, 0) as life
    from players pl left join mins on mins.user_id = pl.id left join ver on ver.user_id = pl.id left join life on life.user_id = pl.id
    where pl.id = auth.uid() or coalesce(mins.m, 0) > 0
  ),
  ranked as (
    select b.*, rank() over (order by b.points desc, b.username) as r, count(*) over () as total from board b
  )
  select r, id, username, avatar_url, points, streak, id = auth.uid(),
         friends_only and id <> auth.uid() and public.training_now(id), total, public.rank_of(life::int), null::text, verified, life
  from ranked where r <= 50 or id = auth.uid() order by r limit 51;
$$;
revoke all on function public.leaderboard(text, boolean) from public, anon;
grant execute on function public.leaderboard(text, boolean) to authenticated;

-- ---------- TV: the full playtime (what players really played, never corrected) ----------
create or replace function public.tv_stats(k text)
returns jsonb language plpgsql stable security definer set search_path to '' as $function$
declare
  day0 timestamptz := (date_trunc('day', now() at time zone 'Europe/Berlin')) at time zone 'Europe/Berlin';
  today date := (now() at time zone 'Europe/Berlin')::date;
  week0 date := date_trunc('week', (now() at time zone 'Europe/Berlin'))::date;
begin
  if k is null or not exists (select 1 from private.app_keys where name = 'tv' and value = k) then
    raise exception 'forbidden' using errcode = '42501';
  end if;
  return jsonb_build_object(
    'now', now(),
    'training', (select count(*) from public.user_state s where s.updated_at > now() - interval '4 minutes'
                  and coalesce((s.session ->> 'active')::boolean, false) and s.session ->> 'status' in ('laeuft', 'wechsel')),
    'online', (select count(*) from public.user_state s where s.updated_at > now() - interval '5 minutes'),
    'players', (select count(*) from public.profiles),
    'new_today', (select count(*) from public.profiles where created_at >= day0),
    'new_week', (select count(*) from public.profiles where created_at >= week0::timestamp at time zone 'Europe/Berlin'),
    'revenue_cents', (select coalesce(sum(amount_cents), 0) from public.commissions where coalesce(status, '') not in ('refunded', 'failed')),
    'minutes_today', (select coalesce(sum(greatest(played, minutes)), 0) from public.training_days where day = today),
    'minutes_total', (select coalesce(sum(greatest(played, minutes)), 0) from public.training_days),
    'minutes_week', (select coalesce(sum(greatest(played, minutes)), 0) from public.training_days where day >= week0),
    'runs_today', (select count(*) from public.routine_runs where day = today),
    'trained_today', (select count(distinct user_id) from public.training_days where day = today and greatest(played, minutes) > 0),
    'signups_14d', (select jsonb_agg(c order by d) from (
        select g::date d, (select count(*) from public.profiles p where (p.created_at at time zone 'Europe/Berlin')::date = g::date) c
        from generate_series(today - 13, today, interval '1 day') g) x),
    'top_week', (select coalesce(jsonb_agg(jsonb_build_object('name', username, 'min', m) order by m desc), '[]'::jsonb) from (
        select p.username, sum(greatest(t.played, t.minutes)) m from public.training_days t join public.profiles p on p.id = t.user_id
        where t.day >= week0 group by p.username having sum(greatest(t.played, t.minutes)) > 0 order by m desc limit 3) y),
    'newest', (select username from public.profiles order by created_at desc limit 1)
  );
end $function$;
