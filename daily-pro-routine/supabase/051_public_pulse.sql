-- 051: numbers for the owner's iPhone widget, served by the worker at /api/pulse (no key in the widget).
-- Only counts that are fine to be public: players, live counts, peaks, playtime, sign-ups. No names.
-- Revenue stays only in tv_stats (behind the TV key).
create or replace function public.public_pulse()
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare
  day0 timestamptz := (date_trunc('day', now() at time zone 'Europe/Berlin')) at time zone 'Europe/Berlin';
  today date := (now() at time zone 'Europe/Berlin')::date;
  week0 date := date_trunc('week', (now() at time zone 'Europe/Berlin'))::date;
begin
  return jsonb_build_object(
    'now', now(),
    'training', (select count(*) from public.user_state s where s.updated_at > now() - interval '4 minutes'
                  and coalesce((s.session ->> 'active')::boolean, false) and s.session ->> 'status' in ('laeuft', 'wechsel')),
    'online', (select count(*) from public.user_state s where s.updated_at > now() - interval '5 minutes'),
    'players', (select count(*) from public.profiles),
    'new_today', (select count(*) from public.profiles where created_at >= day0),
    'new_week', (select count(*) from public.profiles where created_at >= week0::timestamp at time zone 'Europe/Berlin'),
    'minutes_today', (select coalesce(sum(greatest(played, minutes)), 0) from public.training_days where day = today),
    'minutes_week', (select coalesce(sum(greatest(played, minutes)), 0) from public.training_days where day >= week0),
    'minutes_total', (select coalesce(sum(greatest(played, minutes)), 0) from public.training_days),
    'trained_today', (select count(distinct user_id) from public.training_days where day = today and greatest(played, minutes) > 0),
    'signups_14d', (select jsonb_agg(c order by d) from (
        select g::date d, (select count(*) from public.profiles p where (p.created_at at time zone 'Europe/Berlin')::date = g::date) c
        from generate_series(today - 13, today, interval '1 day') g) x),
    'peaks', jsonb_build_object(
      'd1', (select jsonb_build_object('n', online, 'at', at) from public.concurrency where at > now() - interval '24 hours' order by online desc, at desc limit 1),
      'd1_training', (select jsonb_build_object('n', training, 'at', at) from public.concurrency where at > now() - interval '24 hours' order by training desc, at desc limit 1),
      'd7', (select jsonb_build_object('n', online, 'at', at) from public.concurrency where at > now() - interval '7 days' order by online desc, at desc limit 1),
      'd7_training', (select jsonb_build_object('n', training, 'at', at) from public.concurrency where at > now() - interval '7 days' order by training desc, at desc limit 1))
  );
end $$;
revoke execute on function public.public_pulse() from public;
grant execute on function public.public_pulse() to anon, authenticated;
