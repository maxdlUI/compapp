-- 042: Insights (dev-only page #insights). Anonymous usage events from the app, Windows installs, site downloads.
-- Events: no names, no IP, no user id; a random id per browser (rl.anon). Kept 90 days. Players can turn it off.
-- All tables are closed (RLS on, no grants); writes go through track / app_ping / count_download, reads only through insights() for devs.

create table if not exists public.events (
  id bigserial primary key,
  at timestamptz not null default now(),
  anon text not null check (anon ~ '^[a-z0-9]{8,40}$'),
  sess text check (sess ~ '^[a-z0-9]{4,40}$'),
  name text not null check (name ~ '^[a-z_]{2,24}$'),
  page text check (length(page) <= 30),
  label text check (length(label) <= 60),
  n int, of_n int, ms int,
  src text check (length(src) <= 40),
  device text check (device in ('phone', 'pc', 'app')),
  ver text check (length(ver) <= 16),
  signed boolean
);
create index if not exists events_at on public.events (at);
create index if not exists events_name_at on public.events (name, at);
alter table public.events enable row level security;
revoke all on public.events from anon, authenticated;

create table if not exists public.event_caps (anon text not null, day date not null, n int not null default 0, primary key (anon, day));
alter table public.event_caps enable row level security;
revoke all on public.event_caps from anon, authenticated;

-- p = {anon, sess, src, device, ver, signed, ev: [{name, page, label, n, of, ms, ago}]}  (ago = ms since the event happened, max 10 min)
create or replace function public.track(p jsonb)
returns void language plpgsql security definer set search_path = '' as $$
declare a text := lower(coalesce(p ->> 'anon', '')); cnt int; k int;
begin
  if a !~ '^[a-z0-9]{8,40}$' or jsonb_typeof(p -> 'ev') <> 'array' then return; end if;
  k := least(jsonb_array_length(p -> 'ev'), 40);
  insert into public.event_caps (anon, day, n) values (a, current_date, k)
    on conflict (anon, day) do update set n = public.event_caps.n + excluded.n returning n into cnt;
  if cnt > 3000 then return; end if;
  insert into public.events (at, anon, sess, name, page, label, n, of_n, ms, src, device, ver, signed)
  select now() - make_interval(secs => least(greatest(coalesce((e ->> 'ago')::numeric, 0), 0), 600000) / 1000.0),
         a,
         case when lower(p ->> 'sess') ~ '^[a-z0-9]{4,40}$' then lower(p ->> 'sess') end,
         e ->> 'name',
         left(e ->> 'page', 30), left(e ->> 'label', 60),
         case when (e ->> 'n') ~ '^\d{1,6}$' then (e ->> 'n')::int end,
         case when (e ->> 'of') ~ '^\d{1,6}$' then (e ->> 'of')::int end,
         case when (e ->> 'ms') ~ '^\d{1,9}$' then least((e ->> 'ms')::int, 86400000) end,
         left(p ->> 'src', 40),
         case when p ->> 'device' in ('phone', 'pc', 'app') then p ->> 'device' end,
         left(p ->> 'ver', 16),
         coalesce((p ->> 'signed')::boolean, false)
  from (select e from jsonb_array_elements(p -> 'ev') e limit 40) x
  where (e ->> 'name') ~ '^[a-z_]{2,24}$';
end $$;
revoke execute on function public.track(jsonb) from public;
grant execute on function public.track(jsonb) to anon, authenticated;

-- Windows app: one ping per app start. id = random install id kept in %APPDATA%/Repline/install.json.
create table if not exists public.app_installs (
  id text primary key check (id ~ '^[a-z0-9-]{8,40}$'),
  first_at timestamptz not null default now(),
  last_at timestamptz not null default now(),
  last_day date not null default current_date,
  version text check (length(version) <= 16),
  launches int not null default 1,
  days int not null default 1
);
alter table public.app_installs enable row level security;
revoke all on public.app_installs from anon, authenticated;

create or replace function public.app_ping(p_id text, p_ver text)
returns void language sql security definer set search_path = '' as $$
  insert into public.app_installs (id, version) select lower(p_id), left(p_ver, 16) where lower(p_id) ~ '^[a-z0-9-]{8,40}$'
  on conflict (id) do update set last_at = now(), version = excluded.version,
    launches = public.app_installs.launches + 1,
    days = public.app_installs.days + case when public.app_installs.last_day < current_date then 1 else 0 end,
    last_day = current_date
  where public.app_installs.last_at < now() - interval '20 seconds';
$$;
revoke execute on function public.app_ping(text, text) from public;
grant execute on function public.app_ping(text, text) to anon, authenticated;

-- Installer downloads, counted by the site worker (/download/windows).
create table if not exists public.download_counts (day date primary key, n int not null default 0);
alter table public.download_counts enable row level security;
revoke all on public.download_counts from anon, authenticated;

create or replace function public.count_download()
returns void language sql security definer set search_path = '' as $$
  insert into public.download_counts (day, n) values (current_date, 1)
  on conflict (day) do update set n = least(public.download_counts.n + 1, 100000);
$$;
revoke execute on function public.count_download() from public;
grant execute on function public.count_download() to anon, authenticated;

-- Keep events 90 days.
select cron.unschedule('repline-events-cleanup') where exists (select 1 from cron.job where jobname = 'repline-events-cleanup');
select cron.schedule('repline-events-cleanup', '17 3 * * *',
  $$delete from public.events where at < now() - interval '90 days'; delete from public.event_caps where day < current_date - 3;$$);

-- Everything the Insights page shows, for one period (days back; 0 = today). Devs only.
create or replace function public.insights(p_days int default 7)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare
  d int := greatest(0, least(coalesce(p_days, 7), 400));
  t0 timestamptz := (date_trunc('day', now() at time zone 'Europe/Berlin') - make_interval(days => d)) at time zone 'Europe/Berlin';
  day0 date := (now() at time zone 'Europe/Berlin')::date - d;
  r jsonb;
begin
  if not coalesce((select is_dev from public.profiles where id = auth.uid()), false) then
    raise exception 'forbidden' using errcode = '42501';
  end if;
  with
  np as (select id, created_at from public.profiles where created_at >= t0),
  ev as (select * from public.events where at >= t0),
  pv as (select * from ev where name = 'page'),
  starters as (select distinct r.user_id from public.routine_runs r join np on np.id = r.user_id),
  finishers as (select distinct r.user_id from public.routine_runs r join np on np.id = r.user_id
                where r.finished_at is not null and coalesce(r.reason, '') <> 'part'),
  twoday as (select t.user_id from public.training_days t join np on np.id = t.user_id
             where t.minutes > 0 or coalesce(t.played, 0) > 0 group by 1 having count(*) >= 2),
  sess_last as (select distinct on (anon, coalesce(sess, '')) page from pv order by anon, coalesce(sess, ''), at desc)
  select jsonb_build_object(
    'days', d, 'since', t0, 'now', now(),
    'tracking_since', (select min(at) from public.events),
    'kpi', jsonb_build_object(
      'players', (select count(*) from public.profiles),
      'new_players', (select count(*) from np),
      'trained', (select count(distinct user_id) from public.training_days where day >= day0 and (minutes > 0 or coalesce(played, 0) > 0)),
      'ever_started', (select count(distinct user_id) from public.routine_runs),
      'visitors_ev', (select count(distinct anon) from ev),
      'visitors_days', (select coalesce(sum(visits), 0) from public.visit_counts where day >= day0),
      'sessions', (select count(distinct (anon, sess)) from ev where sess is not null),
      'avg_session_ms', (select coalesce(avg(ms), 0)::int from ev where name = 'session_end' and ms between 3000 and 14400000),
      'downloads', (select coalesce(sum(n), 0) from public.download_counts where day >= day0),
      'installs', (select count(*) from public.app_installs where first_at >= t0),
      'installs_total', (select count(*) from public.app_installs),
      'apps_active7', (select count(*) from public.app_installs where last_at >= now() - interval '7 days'),
      'paid', (select count(distinct payer_id) from public.commissions where created_at >= t0)
    ),
    'funnel', jsonb_build_object(
      'visitors', (select count(distinct anon) from ev),
      'signed_up', (select count(*) from np),
      'opened_plan', (select count(distinct anon) from pv where page = 'plan'),
      'pressed_start', (select count(distinct anon) from ev where name = 'run_start'),
      'started', (select count(*) from starters),
      'finished', (select count(*) from finishers),
      'second_day', (select count(*) from twoday),
      'paid', (select count(distinct payer_id) from public.commissions where created_at >= t0)
    ),
    'clicks', (select coalesce(jsonb_agg(x order by x.players desc, x.n desc), '[]') from (
        select label, page, count(*) n, count(distinct anon) players from ev
        where name = 'click' and label is not null group by 1, 2 order by count(distinct anon) desc, count(*) desc limit 20) x),
    'pages', (select coalesce(jsonb_agg(x order by x.views desc), '[]') from (
        select page, count(*) views, count(distinct anon) players,
          (select coalesce(avg(ms), 0)::int from ev e2 where e2.name = 'page_time' and e2.page = pv.page and e2.ms between 500 and 7200000) avg_ms,
          (select count(*) from sess_last s where s.page = pv.page) exits
        from pv where page is not null group by page order by count(*) desc limit 20) x),
    'cohort', (select coalesce(jsonb_agg(x order by x.wk), '[]') from (
        select wk, count(*) n,
          count(*) filter (where exists (select 1 from public.training_days a where a.user_id = p.id and a.day between p.d0 and p.d0 + 6 and (a.minutes > 0 or coalesce(a.played, 0) > 0))) w0,
          case when max(p.d0) + 13 < current_date then count(*) filter (where exists (select 1 from public.training_days a where a.user_id = p.id and a.day between p.d0 + 7 and p.d0 + 13 and (a.minutes > 0 or coalesce(a.played, 0) > 0))) end w1,
          case when max(p.d0) + 20 < current_date then count(*) filter (where exists (select 1 from public.training_days a where a.user_id = p.id and a.day between p.d0 + 14 and p.d0 + 20 and (a.minutes > 0 or coalesce(a.played, 0) > 0))) end w2
        from (select id, date_trunc('week', created_at)::date wk, created_at::date d0 from public.profiles where created_at >= now() - interval '10 weeks') p
        group by wk) x),
    'quit', (select coalesce(jsonb_agg(x order by x.k), '[]') from (
        select case when label = 'done' then 99 else least(coalesce(n, 0) + 1, 5) end k, count(*) runs
        from ev where name = 'run_end' group by 1) x),
    'run_ends', (select count(*) from ev where name = 'run_end'),
    'sources', (select coalesce(jsonb_agg(x order by x.visits desc), '[]') from (
        select v.src, sum(v.visits) visits,
          (select count(*) from np join public.profiles pp on pp.id = np.id where pp.signup_src = v.src) signups
        from public.visit_counts v where v.day >= day0 group by v.src order by sum(v.visits) desc limit 12) x),
    'goals', (select coalesce(jsonb_agg(x order by x.runs desc), '[]') from (
        select case when goal like 'my-%' then 'my routines' else goal end goal, count(*) runs, count(distinct user_id) players
        from public.routine_runs where started_at >= t0 group by 1 order by count(*) desc limit 12) x),
    'devices', (select coalesce(jsonb_object_agg(device, c), '{}') from (select device, count(distinct anon) c from ev where device is not null group by 1) x),
    'run_src', (select coalesce(jsonb_object_agg(source, c), '{}') from (select coalesce(source, '?') source, count(*) c from public.routine_runs where started_at >= t0 group by 1) x),
    'hours', (select coalesce(jsonb_agg(c order by h), '[]') from (
        select h, (select count(*) from public.routine_runs r where r.started_at >= t0 and extract(hour from r.started_at at time zone 'Europe/Berlin') = h) c
        from generate_series(0, 23) h) x),
    'versions', (select coalesce(jsonb_agg(x order by x.n desc), '[]') from (
        select version, count(*) n from public.app_installs where last_at >= now() - interval '14 days' group by 1 order by 2 desc limit 6) x),
    'never_opened', (select count(*) from public.app_installs where launches <= 1 and first_at < now() - interval '1 day'),
    'errors', (select coalesce(jsonb_agg(x order by x.at desc), '[]') from (
        select at, page, label, ver, device from ev where name = 'error' order by at desc limit 12) x),
    'error_count', (select count(*) from ev where name = 'error'),
    'feed', (select coalesce(jsonb_agg(x order by x.at desc), '[]') from (
        select at, name, page, label, device, src, signed from public.events order by at desc limit 30) x)
  ) into r;
  return r;
end $$;
revoke execute on function public.insights(int) from public, anon;
grant execute on function public.insights(int) to authenticated;
