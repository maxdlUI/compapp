-- Launch phase extended by two months (owner, 11 Dec 2026): every signed-in player has Pro
-- until 13 Feb 2027 00:00 Berlin time (last free day 12 Feb 2027). Plan days from ranks and
-- invites start after that date.
create or replace function public.effective_plan(uid uuid)
 returns text language sql stable security definer set search_path to ''
as $function$
  select coalesce((
    select case
      when p.is_dev or now() < timestamptz '2027-02-13 00:00:00+01' then 'pro'
      when p.plan = 'pro' or (p.bonus_plan = 'pro' and p.bonus_until > now()) then 'pro'
      when p.plan = 'standard' or (p.bonus_plan = 'standard' and p.bonus_until > now()) then 'standard'
      else 'free' end
    from public.profiles p where p.id = uid), 'free');
$function$;

create or replace function public.grant_plan_later(uid uuid, new_plan text, days integer)
 returns void language sql security definer set search_path to ''
as $function$
  update public.profiles set
    bonus_plan = case when new_plan = 'pro' or (bonus_plan = 'pro' and bonus_until > now()) then 'pro' else 'standard' end,
    bonus_until = greatest(coalesce(bonus_until, now()), now(), timestamptz '2027-02-13 00:00:00+01') + make_interval(days => days)
  where id = uid;
$function$;

-- rank/invite days already granted were stacked on 13 Dec 2026 00:00 Berlin (they end at Berlin
-- midnight); move them behind the new end. Dev gifts (any other time of day) stay as they are.
update public.profiles
   set bonus_until = bonus_until + (timestamptz '2027-02-13 00:00:00+01' - timestamptz '2026-12-13 00:00:00+01')
 where bonus_until > timestamptz '2026-12-13 00:00:00+01'
   and (bonus_until at time zone 'Europe/Berlin')::time = time '00:00';
