-- Fair playtime (1 Dec 2026). Bug: minutes of routines that were started but never finished stayed on the
-- leaderboard (the clamp allowed "running" runs for up to 12 hours, even when the player had left).
-- Now a run that isn't counted only allows minutes while it can really still be running (planned time + 30 min),
-- and an hourly job re-checks today and yesterday, so minutes of abandoned runs drop out again.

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
  select count(*) filter (where counted),
         coalesce(sum(least(planned_min + 30, extract(epoch from (coalesce(finished_at, now()) - started_at)) / 60))
                  filter (where counted or (finished_at is null and started_at > now() - make_interval(mins => planned_min + 30))), 0)::int
    into cnt, mins
  from public.routine_runs where user_id = new.user_id and day = new.day;
  new.routines := least(coalesce(new.routines, 0), cnt);
  new.minutes := least(coalesce(new.minutes, 0), mins, 1440);
  return new;
end; $$;

-- re-check recent days: the trigger can only lower minutes, never raise them
create or replace function public.reclamp_recent()
returns void language sql security definer set search_path to ''
as $$ update public.training_days set minutes = minutes where day >= current_date - 1 and minutes > 0; $$;
revoke execute on function public.reclamp_recent() from public, anon, authenticated;

select cron.unschedule('repline-reclamp') where exists (select 1 from cron.job where jobname = 'repline-reclamp');
select cron.schedule('repline-reclamp', '17 * * * *', $$select public.reclamp_recent()$$);

-- December so far (only the owner's dev account had minutes from unfinished runs)
update public.training_days set minutes = minutes where day >= '2026-12-01' and minutes > 0;
