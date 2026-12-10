-- 047: players at the same time (TV dashboard /tv: peaks for 24 h and 7 days). A pg_cron job samples every minute:
--   online   = greatest(signed-in players whose app synced in the last 5 min, browsers that sent an event in the last 5 min, training)
--   training = players with an open routine run (heartbeat or start in the last 3 min)
-- Peaks for 24 h and 7 days are in tv_stats() ('peaks') and concurrency_peaks() (devs only). Days before the sampler were
-- filled once from events (since 6 Dec 2026) and routine_runs. Samples are kept 35 days.

create table if not exists public.concurrency (
  at timestamptz primary key,
  online int not null default 0,
  training int not null default 0,
  filled boolean not null default false   -- true = back-filled estimate, not a live sample
);
alter table public.concurrency enable row level security;
revoke all on public.concurrency from anon, authenticated;

create or replace function private.sample_concurrency()
returns void language plpgsql security definer set search_path = '' as $$
declare t timestamptz := date_trunc('minute', now()); tr int; su int; ev int;
begin
  select greatest(
      (select count(distinct user_id) from public.routine_runs
        where finished_at is null and coalesce(beat_at, started_at) > now() - interval '3 minutes'),
      (select count(*) from public.user_state s where s.updated_at > now() - interval '4 minutes'
        and coalesce((s.session ->> 'active')::boolean, false) and s.session ->> 'status' in ('laeuft', 'wechsel')))
    into tr;
  select count(*) into su from public.user_state where updated_at > now() - interval '5 minutes';
  select count(distinct anon) into ev from public.events where at > now() - interval '5 minutes';
  insert into public.concurrency (at, online, training) values (t, greatest(su, ev, tr), tr)
    on conflict (at) do update set online = excluded.online, training = excluded.training, filled = false;
  delete from public.concurrency where at < now() - interval '35 days';
end $$;
revoke execute on function private.sample_concurrency() from public;

select cron.unschedule('repline-concurrency') where exists (select 1 from cron.job where jobname = 'repline-concurrency');
select cron.schedule('repline-concurrency', '* * * * *', $$select private.sample_concurrency()$$);

-- One-time back-fill, minute by minute, for the last 7 days.
insert into public.concurrency (at, online, training, filled)
select g,
  greatest(
    (select count(distinct anon) from public.events e where e.at > g - interval '5 minutes' and e.at <= g),
    tr.n),
  tr.n, true
from generate_series(date_trunc('minute', now() - interval '7 days'), date_trunc('minute', now()) - interval '1 minute', interval '1 minute') g
cross join lateral (
  select count(distinct r.user_id)::int n from public.routine_runs r
  where r.started_at <= g
    and coalesce(r.finished_at, greatest(r.beat_at + interval '2 minutes', r.started_at + interval '2 minutes')) >= g
) tr
on conflict (at) do nothing;

create or replace function public.concurrency_peaks()
returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if not coalesce((select is_dev from public.profiles where id = auth.uid()), false) then
    raise exception 'forbidden' using errcode = '42501';
  end if;
  return jsonb_build_object(
    'now', (select jsonb_build_object('online', online, 'training', training, 'at', at) from public.concurrency order by at desc limit 1),
    'd1_online', (select jsonb_build_object('n', online, 'at', at) from public.concurrency where at > now() - interval '24 hours' order by online desc, at desc limit 1),
    'd1_training', (select jsonb_build_object('n', training, 'at', at) from public.concurrency where at > now() - interval '24 hours' order by training desc, at desc limit 1),
    'd7_online', (select jsonb_build_object('n', online, 'at', at) from public.concurrency where at > now() - interval '7 days' order by online desc, at desc limit 1),
    'd7_training', (select jsonb_build_object('n', training, 'at', at) from public.concurrency where at > now() - interval '7 days' order by training desc, at desc limit 1),
    -- hourly maxima for the small chart (last 7 days)
    'hours', (select coalesce(jsonb_agg(jsonb_build_array(h, o, t) order by h), '[]'::jsonb) from (
        select date_trunc('hour', at) h, max(online) o, max(training) t from public.concurrency
        where at > now() - interval '7 days' group by 1) x),
    'live_since', (select min(at) from public.concurrency where not filled)
  );
end $$;
revoke execute on function public.concurrency_peaks() from public, anon;
grant execute on function public.concurrency_peaks() to authenticated;

-- TV: tv_stats() gets 'peaks' (same body as 036 plus this key).
create or replace function public.tv_stats(k text)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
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
    'newest', (select username from public.profiles order by created_at desc limit 1),
    'peaks', jsonb_build_object(
      'd1', (select jsonb_build_object('n', online, 'at', at) from public.concurrency where at > now() - interval '24 hours' order by online desc, at desc limit 1),
      'd1_training', (select jsonb_build_object('n', training, 'at', at) from public.concurrency where at > now() - interval '24 hours' order by training desc, at desc limit 1),
      'd7', (select jsonb_build_object('n', online, 'at', at) from public.concurrency where at > now() - interval '7 days' order by online desc, at desc limit 1),
      'd7_training', (select jsonb_build_object('n', training, 'at', at) from public.concurrency where at > now() - interval '7 days' order by training desc, at desc limit 1))
  );
end $$;
