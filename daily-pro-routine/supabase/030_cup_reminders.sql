-- "Remind me 45 min before" for cups (1 Dec 2026). A player turns it on for one listed cup window;
-- the edge function `cups` ({"remind": true}) sends a Discord DM 45 minutes before the start.
-- pg_cron checks every 5 minutes and only calls the function when a reminder is due (no wasted calls).

create table if not exists public.cup_reminders (
  user_id uuid not null references auth.users (id) on delete cascade,
  window_id text not null check (char_length(window_id) <= 120),
  name text not null check (char_length(name) <= 120),
  starts_at timestamptz not null,
  sent_at timestamptz,
  created_at timestamptz not null default now(),
  primary key (user_id, window_id)
);
create index if not exists cup_reminders_due on public.cup_reminders (starts_at) where sent_at is null;
alter table public.cup_reminders enable row level security;
drop policy if exists cup_rem_read on public.cup_reminders;
create policy cup_rem_read on public.cup_reminders for select to authenticated using (user_id = auth.uid());
revoke insert, update, delete on public.cup_reminders from anon, authenticated;
grant select on public.cup_reminders to authenticated;

-- on = true: remind me for this cup window (must be listed in cups and start in the future); false: remove it.
-- At most 20 open reminders per player.
create or replace function public.cup_remind(p_window text, p_on boolean)
returns jsonb language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); c record;
begin
  if me is null then return jsonb_build_object('error', 'sign_in'); end if;
  if not p_on then delete from public.cup_reminders where user_id = me and window_id = p_window; return jsonb_build_object('ok', true); end if;
  select window_id, name, starts_at into c from public.cups where window_id = p_window and starts_at > now() + interval '5 minutes';
  if not found then return jsonb_build_object('error', 'not_listed'); end if;
  if not exists (select 1 from public.profiles where id = me and discord_id is not null) then return jsonb_build_object('error', 'no_discord'); end if;
  if (select count(*) from public.cup_reminders where user_id = me and sent_at is null and starts_at > now()) >= 20 then return jsonb_build_object('error', 'too_many'); end if;
  insert into public.cup_reminders (user_id, window_id, name, starts_at) values (me, c.window_id, c.name, c.starts_at)
  on conflict (user_id, window_id) do update set starts_at = excluded.starts_at, name = excluded.name, sent_at = null;
  return jsonb_build_object('ok', true, 'joined', (select discord_joined_at is not null from public.profiles where id = me));
end $$;
revoke all on function public.cup_remind(text, boolean) from public, anon;
grant execute on function public.cup_remind(text, boolean) to authenticated;

create or replace function public.ping_cup_reminders()
returns void language plpgsql security definer set search_path to ''
as $$
begin
  if exists (select 1 from public.cup_reminders where sent_at is null and starts_at <= now() + interval '46 minutes' and starts_at > now()) then
    perform net.http_post(url := 'https://wjwjvwjwlipjxsgufffj.supabase.co/functions/v1/cups', headers := private.cron_headers(), body := '{"remind": true}'::jsonb);
  end if;
exception when others then null;
end; $$;
revoke execute on function public.ping_cup_reminders() from public, anon, authenticated;

select cron.unschedule('repline-cup-reminders') where exists (select 1 from cron.job where jobname = 'repline-cup-reminders');
select cron.schedule('repline-cup-reminders', '*/5 * * * *', $$select public.ping_cup_reminders()$$);
