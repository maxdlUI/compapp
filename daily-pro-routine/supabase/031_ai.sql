-- Repline AI (1 Dec 2026): Gemini free tier for the Discord bot and the Personal Plan (edge function `ai`).
-- ai_use counts AI reads per player and day so one player can't use up the free quota. Service role only.

create table if not exists public.ai_uses (
  user_id uuid not null references auth.users (id) on delete cascade,
  day date not null,
  n int not null default 0,
  primary key (user_id, day)
);
alter table public.ai_uses enable row level security;
revoke all on public.ai_uses from anon, authenticated;

create or replace function public.ai_use(p_user uuid, p_day date, p_max int)
returns boolean language plpgsql security definer set search_path = public as $$
declare c int;
begin
  insert into public.ai_uses (user_id, day, n) values (p_user, p_day, 1)
  on conflict (user_id, day) do update set n = public.ai_uses.n + 1
  returning n into c;
  return c <= p_max;
end $$;
revoke all on function public.ai_use(uuid, date, int) from public, anon, authenticated;
grant execute on function public.ai_use(uuid, date, int) to service_role;
