-- Battle Pass giveaway (5 Dec 2026). Players enter with a button in #announcements (edge function `discord`).
-- Only players who ever played a routine on Repline with the same Discord account can enter.
-- pg_cron calls the `discord` function with {"giveaway_draw": true} at the end; it draws a random entry,
-- announces the winner in #announcements and DMs them.
create table if not exists public.giveaways (
  id bigint generated always as identity primary key,
  prize text not null,
  ends_at timestamptz not null,
  channel_id text,
  message_id text,
  winner_discord_id text,
  winner_user_id uuid,
  drawn_at timestamptz,
  created_at timestamptz not null default now()
);
create table if not exists public.giveaway_entries (
  giveaway_id bigint not null references public.giveaways(id) on delete cascade,
  discord_id text not null,
  user_id uuid not null,
  created_at timestamptz not null default now(),
  primary key (giveaway_id, discord_id)
);
alter table public.giveaways enable row level security;
alter table public.giveaway_entries enable row level security;
revoke all on public.giveaways, public.giveaway_entries from anon, authenticated;

-- Ever played a routine: a server run, or playtime in training_days (older routines before runs existed).
create or replace function public.ever_played(u uuid)
returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.routine_runs where user_id = u)
      or exists (select 1 from public.training_days where user_id = u and (coalesce(played, 0) > 0 or coalesce(minutes, 0) > 0));
$$;
revoke all on function public.ever_played(uuid) from public, anon, authenticated;

create or replace function public.ping_giveaway()
returns void language plpgsql security definer set search_path = '' as $$
begin
  if exists (select 1 from public.giveaways where drawn_at is null and ends_at <= now()) then
    perform net.http_post(
      url := 'https://wjwjvwjwlipjxsgufffj.supabase.co/functions/v1/discord',
      headers := private.cron_headers(),
      body := '{"giveaway_draw": true}'::jsonb
    );
  end if;
exception when others then null;
end; $$;
revoke all on function public.ping_giveaway() from public, anon, authenticated;

-- Checks every 5 minutes; does nothing unless a giveaway is due.
select cron.schedule('repline-giveaway', '*/5 * * * *', $$select public.ping_giveaway()$$);

insert into public.giveaways (prize, ends_at, channel_id)
values ('Fortnite Battle Pass', '2026-12-08 18:00:00+00', '1570387421269467186');
