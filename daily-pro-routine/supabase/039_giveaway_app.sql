-- Battle Pass giveaway in the app (5 Dec 2026): popup on open until the player is in, card on Today.
-- Same entries as the Discord button (038_giveaway.sql), keyed by the player's Discord id.
create or replace function public.giveaway_state()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare g public.giveaways; me uuid := auth.uid(); n int; did text;
begin
  select * into g from public.giveaways order by (drawn_at is null) desc, ends_at desc limit 1;
  if g.id is null or g.ends_at < now() - interval '3 days' then return null; end if;
  select count(*) into n from public.giveaway_entries where giveaway_id = g.id;
  if me is not null then select discord_id into did from public.profiles where id = me; end if;
  return jsonb_build_object('id', g.id, 'prize', g.prize, 'ends_at', g.ends_at, 'entries', n,
    'open', g.drawn_at is null and g.ends_at > now(),
    'won', me is not null and g.winner_user_id = me,
    'winner', case when g.winner_user_id is not null then (select username from public.profiles where id = g.winner_user_id) end,
    'entered', me is not null and exists (select 1 from public.giveaway_entries where giveaway_id = g.id and (user_id = me or discord_id = did)),
    'eligible', me is not null and public.ever_played(me));
end; $$;
revoke all on function public.giveaway_state() from public;
grant execute on function public.giveaway_state() to anon, authenticated;

create or replace function public.giveaway_enter(p_id bigint)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); g public.giveaways; did text;
begin
  if me is null then return jsonb_build_object('error', 'sign_in'); end if;
  select * into g from public.giveaways where id = p_id;
  if g.id is null or g.drawn_at is not null or g.ends_at <= now() then return jsonb_build_object('error', 'ended'); end if;
  select discord_id into did from public.profiles where id = me;
  if did is null then return jsonb_build_object('error', 'no_discord'); end if;
  if not public.ever_played(me) then return jsonb_build_object('error', 'not_played'); end if;
  insert into public.giveaway_entries (giveaway_id, discord_id, user_id) values (g.id, did, me) on conflict do nothing;
  return public.giveaway_state();
end; $$;
revoke all on function public.giveaway_enter(bigint) from public, anon;
grant execute on function public.giveaway_enter(bigint) to authenticated;
