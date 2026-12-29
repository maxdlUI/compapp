-- 1.56.0: the public minutes use the server's count (the app's own "played" counted finished sets twice until 1.55.0);
-- advisor fixes: auth.uid() once per query, fixed search_path.
create or replace function public.public_stats() returns jsonb language sql stable security definer set search_path to 'public' as $$
  select jsonb_build_object(
    'players', (select count(*) from public.profiles where not is_dev),
    'minutes', (select coalesce(sum(life), 0) from public.player_stats()));
$$;
alter policy cup_rem_read on public.cup_reminders using (user_id = (select auth.uid()));
alter policy next_plans_read on public.next_plans using (user_id = (select auth.uid()));
alter function private.poll_ends(text) set search_path to '';
-- tv_stats: same rule (real minutes since the server counts them)
do $do$
declare d text := pg_get_functiondef('public.tv_stats(text)'::regprocedure);
begin
  d := replace(d, 'greatest(t.played, t.minutes)', 'case when t.day < public.new_rule_since() then greatest(t.played, t.minutes) else t.minutes end');
  d := replace(d, 'greatest(played, minutes)', 'case when day < public.new_rule_since() then greatest(played, minutes) else minutes end');
  execute d;
end $do$;
