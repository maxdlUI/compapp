-- 051 · Discord community bot (19 Dec 2026)
-- Edge function `community` (cron key): rank roles synced from Elo every hour, weekly Top 3 (Monday 18:00 Berlin)
-- and monthly winners (1st, 18:00 Berlin) in #leaderboard, today's cups (09:00 Berlin) in #cups. Devs never listed.

create table if not exists public.discord_ranks (
  user_id uuid primary key references public.profiles(id) on delete cascade,
  rank text not null,
  synced_at timestamptz not null default now()
);
alter table public.discord_ranks enable row level security;
revoke all on public.discord_ranks from anon, authenticated;

-- players whose Discord rank role is missing or out of date
create or replace function public.community_rank_changes()
returns table(user_id uuid, discord_id text, rank text, prev text)
language sql stable security definer set search_path to ''
as $$
  select p.id, p.discord_id::text, public.rank_of(coalesce(s.elo, 1000)), d.rank
  from public.profiles p
  left join public.player_stats() s on s.user_id = p.id
  left join public.discord_ranks d on d.user_id = p.id
  where p.discord_id is not null and d.rank is distinct from public.rank_of(coalesce(s.elo, 1000));
$$;
revoke execute on function public.community_rank_changes() from public, anon, authenticated;
grant execute on function public.community_rank_changes() to service_role;

-- top n by playtime in [d0, d1), devs excluded (same board as period_rank / claim_rewards)
create or replace function public.community_top(d0 date, d1 date, n int)
returns table(rk bigint, username text, discord_id text, minutes bigint)
language sql stable security definer set search_path to ''
as $$
  with mins as (
    select t.user_id, sum(t.minutes)::bigint as m from public.training_days t
    where t.day >= d0 and t.day < d1 group by t.user_id
  ), board as (
    select p.username, p.discord_id::text as discord_id, mins.m from mins join public.profiles p on p.id = mins.user_id
    where not coalesce(p.is_dev, false) and mins.m > 0
  ), r as (select rank() over (order by m desc) as rk, username, discord_id, m from board)
  select rk, username, discord_id, m from r where rk <= n order by rk, username;
$$;
revoke execute on function public.community_top(date, date, int) from public, anon, authenticated;
grant execute on function public.community_top(date, date, int) to service_role;

create or replace function public.ping_community(mode text)
returns void language plpgsql security definer set search_path to ''
as $$
begin
  perform net.http_post(url := 'https://wjwjvwjwlipjxsgufffj.supabase.co/functions/v1/community', headers := private.cron_headers(), body := jsonb_build_object('mode', mode));
exception when others then null;
end; $$;
revoke execute on function public.ping_community(text) from public, anon, authenticated;

-- times in UTC; Berlin is UTC+1 in winter (posts land one hour later in summer time)
select cron.unschedule(j) from unnest(array['repline-rank-roles','repline-cups-post','repline-week-top','repline-month-top']) j
  where exists (select 1 from cron.job where jobname = j);
select cron.schedule('repline-rank-roles', '23 * * * *', $$select public.ping_community('ranks')$$);
select cron.schedule('repline-cups-post', '3 8 * * *', $$select public.ping_community('cups')$$);
select cron.schedule('repline-week-top', '0 17 * * 1', $$select public.ping_community('week')$$);
select cron.schedule('repline-month-top', '5 17 1 * *', $$select public.ping_community('month')$$);
