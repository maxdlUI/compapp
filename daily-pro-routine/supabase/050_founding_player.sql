-- 050 · Founding Player (12 Dec 2026)
-- Every account created before 13 Feb 2027 00:00 Berlin (end of Free Pro) is a Founding Player, forever.
-- leaderboard: the unused name_color column is replaced by founded = join month 'YYYY-MM' (null = not founding).
-- team_view: each member gets 'founded' too. The profile card reads profiles.created_at directly.

create or replace function public.founded_month(ts timestamptz)
returns text language sql immutable set search_path to ''
as $$ select case when ts < timestamptz '2027-02-13 00:00:00+01' then to_char(ts at time zone 'Europe/Berlin', 'YYYY-MM') end $$;
revoke execute on function public.founded_month(timestamptz) from public, anon, authenticated;

drop function if exists public.leaderboard(text, boolean);
create function public.leaderboard(period text, friends_only boolean default false)
 returns table(rank bigint, user_id uuid, username text, avatar_url text, points bigint, streak integer, is_me boolean, training_now boolean, total bigint, title text, founded text, verified boolean, life bigint, elo integer)
 language sql stable security definer set search_path to ''
as $function$
  with today as (select (now() at time zone 'Europe/Berlin')::date as d),
  bounds as (
    select case period when 'month' then date_trunc('month', (select d from today))::date
                       when 'elo' then date '2000-01-01'
                       else date_trunc('week', (select d from today))::date end as d0
  ),
  players as (
    select p.id, p.username, p.avatar_url, p.created_at from public.profiles p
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
    select pl.id, pl.username, pl.avatar_url, pl.created_at, coalesce(mins.m, 0) as points, 0 as streak, (ver.user_id is not null) as verified,
           coalesce(ps.life, 0)::bigint as life, coalesce(ps.elo, 1000) as elo
    from players pl left join mins on mins.user_id = pl.id left join ver on ver.user_id = pl.id left join ps on ps.user_id = pl.id
    where pl.id = auth.uid() or (case when period = 'elo' then coalesce(ps.life, 0) > 0 else coalesce(mins.m, 0) > 0 end)
  ),
  ranked as (
    select b.*, rank() over (order by case when period = 'elo' then b.elo else b.points end desc, b.elo desc, b.username) as r,
           count(*) over () as total from board b
  )
  select r, id, username, avatar_url, points, streak, id = auth.uid(),
         friends_only and id <> auth.uid() and public.training_now(id), total, public.rank_of(elo), public.founded_month(created_at), verified, life, elo
  from ranked where r <= 50 or id = auth.uid() order by r limit 51;
$function$;
revoke execute on function public.leaderboard(text, boolean) from public, anon;
grant execute on function public.leaderboard(text, boolean) to authenticated, service_role;

-- team_view (033 + later): add 'founded' per member. Patched in place so the rest of the function stays as it is live.
do $$
declare d text := pg_get_functiondef('public.team_view(uuid)'::regprocedure);
begin
  if position('''founded''' in d) > 0 then return; end if;
  d := replace(d, '''me'', m.user_id = me,', '''me'', m.user_id = me, ''founded'', public.founded_month(p.created_at),');
  if position('''founded''' in d) = 0 then raise exception 'team_view patch failed'; end if;
  execute d;
end $$;
