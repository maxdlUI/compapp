-- Elo (owner, 5 Dec 2026): the main rating on the leaderboard. Ranks come from it; playtime shows small next to it.
-- Elo = 1000 + every counted minute + 10 per routine played to the end + 5 per training day + 30 once for the first.
-- It only goes up with training, so two players in the same rank are told apart by their Elo.
-- Rank thresholds sit at 1000 + the old playtime limits: Grinder 1300, Contender 2200, Semi-Pro 4000, Pro 8200, Elite 19000.

create or replace function public.rank_of(m integer) returns text language sql immutable set search_path = '' as $$
  -- m = Elo
  select case when m >= 19000 then 'Elite' when m >= 8200 then 'Pro' when m >= 4000 then 'Semi-Pro'
              when m >= 2200 then 'Contender' when m >= 1300 then 'Grinder' else 'Rookie' end;
$$;

-- per player: total minutes, whole routines, training days, Elo
create or replace function public.player_stats()
returns table(user_id uuid, life integer, full_runs integer, days integer, elo integer)
language sql stable security definer set search_path = '' as $$
  with t as (
    select user_id,
           sum(case when day < public.new_rule_since() then greatest(played, minutes) else minutes end)::int as life,
           count(*) filter (where minutes > 0 or (day < public.new_rule_since() and played > 0))::int as days
    from public.training_days group by user_id
  ), f as (select user_id, count(*)::int as n from public.routine_runs where counted group by user_id)
  select t.user_id, t.life, coalesce(f.n, 0), t.days,
         1000 + t.life + 10 * coalesce(f.n, 0) + 5 * t.days + case when t.days > 0 then 30 else 0 end
  from t left join f on f.user_id = t.user_id;
$$;
revoke all on function public.player_stats() from public, anon, authenticated;

create or replace function public.my_progress()
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare me uuid := auth.uid(); s record;
begin
  if me is null then return null; end if;
  select * into s from public.player_stats() p where p.user_id = me;
  if not found then
    return jsonb_build_object('life_min', 0, 'full_runs', 0, 'days', 0, 'elo', 1000, 'rank', 'Rookie', 'xp', 0);
  end if;
  return jsonb_build_object('life_min', s.life, 'full_runs', s.full_runs, 'days', s.days, 'elo', s.elo, 'rank', public.rank_of(s.elo),
    'xp', s.life * 10 + s.full_runs * 100 + s.days * 50 + case when s.days > 0 then 300 else 0 end);
end; $$;

create or replace function public.claim_rewards()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid();
  today date := (now() at time zone 'Europe/Berlin')::date;
  w0 date := date_trunc('week', today)::date - 7;
  m0 date := (date_trunc('month', today) - interval '1 month')::date;
  m1 date := date_trunc('month', today)::date;
  rk bigint; q int; have int; out jsonb := '[]'::jsonb; n int; my_elo int; lv record;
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
  select coalesce((select p.elo from public.player_stats() p where p.user_id = me), 1000) into my_elo;
  for lv in select * from (values ('Grinder', 1300, 'standard', 3), ('Contender', 2200, 'standard', 7), ('Semi-Pro', 4000, 'pro', 7),
                                  ('Pro', 8200, 'pro', 30), ('Elite', 19000, 'pro', 90)) v(name, need, plan, days) where my_elo >= v.need loop
    insert into public.rewards values (me, 'rank', lv.name) on conflict do nothing;
    get diagnostics n = row_count;
    if n > 0 then
      perform public.grant_plan_later(me, lv.plan, lv.days);
      out := out || jsonb_build_object('kind', 'rank', 'rank_name', lv.name, 'plan', lv.plan, 'days', lv.days);
    end if;
  end loop;
  return out;
end; $$;

-- period 'elo': everyone by Elo (all time). 'week' / 'month': by playtime in that period (prizes), Elo shown too.
drop function if exists public.leaderboard(text, boolean);
create function public.leaderboard(period text, friends_only boolean default false)
returns table(rank bigint, user_id uuid, username text, avatar_url text, points bigint, streak integer, is_me boolean, training_now boolean,
              total bigint, title text, name_color text, verified boolean, life bigint, elo integer)
language sql stable security definer set search_path to '' as $$
  with today as (select (now() at time zone 'Europe/Berlin')::date as d),
  bounds as (
    select case period when 'month' then date_trunc('month', (select d from today))::date
                       when 'elo' then date '2000-01-01'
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
  ps as (select * from public.player_stats()),
  ver as (
    select distinct rr.user_id from public.routine_runs rr
    where rr.verified and rr.day >= (select d0 from bounds)
  ),
  board as (
    select pl.id, pl.username, pl.avatar_url, coalesce(mins.m, 0) as points, 0 as streak, (ver.user_id is not null) as verified,
           coalesce(ps.life, 0)::bigint as life, coalesce(ps.elo, 1000) as elo
    from players pl left join mins on mins.user_id = pl.id left join ver on ver.user_id = pl.id left join ps on ps.user_id = pl.id
    where pl.id = auth.uid() or (case when period = 'elo' then coalesce(ps.life, 0) > 0 else coalesce(mins.m, 0) > 0 end)
  ),
  ranked as (
    select b.*, rank() over (order by case when period = 'elo' then b.elo else b.points end desc, b.elo desc, b.username) as r,
           count(*) over () as total from board b
  )
  select r, id, username, avatar_url, points, streak, id = auth.uid(),
         friends_only and id <> auth.uid() and public.training_now(id), total, public.rank_of(elo), null::text, verified, life, elo
  from ranked where r <= 50 or id = auth.uid() order by r limit 51;
$$;
revoke all on function public.leaderboard(text, boolean) from public, anon;
grant execute on function public.leaderboard(text, boolean) to authenticated;

-- life_minutes stays for other callers; rank rewards and ranks now come from Elo
