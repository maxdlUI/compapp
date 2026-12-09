-- 1.42.0: invite reward per friend. Before, a player needed 3 friends who trained on 3 days for 1 month Standard
-- (0 referrals in 2 weeks). Now every invited friend who finishes their first routine gives 7 days Standard to both:
-- rewards rows ('invite_friend', friend id) for the inviter and ('invited', inviter id) for the friend. Whoever opens
-- the app first triggers both; each side sees its own notice. Days start after the launch month (grant_plan_later).
-- The old 3-friends month stays on top.
create or replace function public.claim_rewards()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid();
  today date := (now() at time zone 'Europe/Berlin')::date;
  w0 date := date_trunc('week', today)::date - 7;
  m0 date := (date_trunc('month', today) - interval '1 month')::date;
  m1 date := date_trunc('month', today)::date;
  rk bigint; q int; have int; out jsonb := '[]'::jsonb; n int; my_elo int; lv record; fr record;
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
  for fr in select s.referrer_id, s.referred_id from public.referral_signups s
            where (s.referrer_id = me or s.referred_id = me) and s.referrer_id <> s.referred_id
              and exists (select 1 from public.training_days t where t.user_id = s.referred_id and t.routines > 0) loop
    insert into public.rewards values (fr.referrer_id, 'invite_friend', fr.referred_id::text) on conflict do nothing;
    get diagnostics n = row_count;
    if n > 0 then
      perform public.grant_plan_later(fr.referrer_id, 'standard', 7);
      insert into public.rewards values (fr.referred_id, 'invited', fr.referrer_id::text) on conflict do nothing;
      get diagnostics n = row_count;
      if n > 0 then perform public.grant_plan_later(fr.referred_id, 'standard', 7); end if;
    end if;
  end loop;
  for fr in select r.kind, r.period from public.rewards r where r.user_id = me and r.kind in ('invite_friend', 'invited')
            and not exists (select 1 from public.rewards x where x.user_id = me and x.kind = 'seen_' || r.kind and x.period = r.period) loop
    insert into public.rewards values (me, 'seen_' || fr.kind, fr.period) on conflict do nothing;
    out := out || jsonb_build_object('kind', fr.kind, 'plan', 'standard', 'days', 7,
      'name', (select p.username from public.profiles p where p.id = fr.period::uuid));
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
