-- Get the Windows app (1.42.0, 9 Dec 2026). On a phone, "Send it to my PC" makes the Repline bot DM the download page
-- link (#get) right away: a 'pc:app' row in the cup reminder queue (sent 45 min before starts_at, so starts_at = now + 45 min),
-- then the queue is pinged at once. At most once every 2 minutes per player.
create or replace function public.send_app_link()
returns jsonb language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); prev timestamptz;
begin
  if me is null then return jsonb_build_object('error', 'sign_in'); end if;
  if not exists (select 1 from public.profiles where id = me and discord_id is not null) then return jsonb_build_object('error', 'no_discord'); end if;
  select starts_at into prev from public.cup_reminders where user_id = me and window_id = 'pc:app';
  if prev is not null and prev > now() + interval '43 minutes' then return jsonb_build_object('error', 'soon'); end if;
  insert into public.cup_reminders (user_id, window_id, name, starts_at) values (me, 'pc:app', 'Repline for Windows', now() + interval '45 minutes')
  on conflict (user_id, window_id) do update set starts_at = excluded.starts_at, name = excluded.name, sent_at = null;
  perform public.ping_cup_reminders();
  return jsonb_build_object('ok', true, 'joined', (select discord_joined_at is not null from public.profiles where id = me));
end $$;
revoke all on function public.send_app_link() from public, anon;
grant execute on function public.send_app_link() to authenticated;
