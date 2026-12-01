-- Cup calendar (1 Dec 2026). Fortnite cups and their time windows per region, filled by the edge function `cups`
-- from Cito API (free plan, 500 calls a month: synced every 2 hours = about 360 calls). Key: secret CITO_API_KEY.
-- Keeps the last 35 days too: Epic lists cups only a few days ahead, so the app shows weekly cups as "expected".
-- Everyone can read (also visitors); only the service role writes. Devs can add a missing cup with SQL (source 'manual').

create table if not exists public.cups (
  window_id text primary key check (char_length(window_id) <= 120),
  event_id text not null check (char_length(event_id) <= 120),
  name text not null check (char_length(name) <= 120),
  round_name text check (round_name is null or char_length(round_name) <= 60),
  region text not null check (region ~ '^[A-Z]{2,5}$'),
  starts_at timestamptz not null,
  ends_at timestamptz not null,
  image text check (image is null or image ~ '^https://cdn2\.unrealengine\.com/[A-Za-z0-9._/%-]+$'),
  source text not null default 'cito' check (source in ('cito', 'manual')),
  updated_at timestamptz not null default now()
);
create index if not exists cups_region_start on public.cups (region, starts_at);
alter table public.cups enable row level security;
drop policy if exists cups_read on public.cups;
create policy cups_read on public.cups for select to anon, authenticated using (true);
revoke insert, update, delete on public.cups from anon, authenticated;
grant select on public.cups to anon, authenticated;

create or replace function public.ping_cups()
returns void language plpgsql security definer set search_path to ''
as $$
begin
  perform net.http_post(url := 'https://wjwjvwjwlipjxsgufffj.supabase.co/functions/v1/cups', headers := private.cron_headers(), body := '{"sync": true}'::jsonb);
exception when others then null;
end; $$;
revoke execute on function public.ping_cups() from public, anon, authenticated;

select cron.unschedule('repline-cups') where exists (select 1 from cron.job where jobname = 'repline-cups');
select cron.schedule('repline-cups', '7 */2 * * *', $$select public.ping_cups()$$);
