-- 048: two public numbers for the landing hero (players signed up, minutes trained in total). No player data.
create or replace function public.public_stats()
returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object(
    'players', (select count(*) from public.profiles where not is_dev),
    'minutes', (select coalesce(sum(greatest(played, minutes)), 0) from public.training_days));
$$;
revoke all on function public.public_stats() from public;
grant execute on function public.public_stats() to anon, authenticated;
