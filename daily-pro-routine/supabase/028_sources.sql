-- Where players come from (1 Dec 2026): TikTok ad, Discord, Google, direct ...
-- Visits: one anonymous counter per day, source and device (phone / pc); no ids, no IP, nothing per person.
-- The page counts a browser at most once a day (localStorage rl.visit).
-- Sign-ups: the first source a browser came from is saved on the player's profile once, right after sign-up.

create table if not exists public.visit_counts (
  day date not null default current_date,
  src text not null check (src ~ '^[a-z0-9.-]{1,40}$'),
  device text not null check (device in ('phone', 'pc')),
  visits int not null default 0,
  primary key (day, src, device)
);
alter table public.visit_counts enable row level security;
revoke all on public.visit_counts from anon, authenticated;

alter table public.profiles add column if not exists signup_src text check (signup_src is null or signup_src ~ '^[a-z0-9.-]{1,40}$');
alter table public.profiles add column if not exists signup_device text check (signup_device is null or signup_device in ('phone', 'pc'));

create or replace function public.track_visit(p_src text, p_device text)
returns void language plpgsql security definer set search_path = public as $$
declare s text := lower(coalesce(p_src, 'direct'));
begin
  if s !~ '^[a-z0-9.-]{1,40}$' then s := 'other'; end if;
  if p_device not in ('phone', 'pc') then return; end if;
  insert into public.visit_counts (day, src, device, visits) values (current_date, s, p_device, 1)
  on conflict (day, src, device) do update set visits = public.visit_counts.visits + 1
  where public.visit_counts.visits < 100000;
end $$;
revoke all on function public.track_visit(text, text) from public;
grant execute on function public.track_visit(text, text) to anon, authenticated;

-- Only for a profile made in the last 2 days, and only once.
create or replace function public.set_signup_source(p_src text, p_device text)
returns void language plpgsql security definer set search_path = public as $$
declare s text := lower(coalesce(p_src, 'direct'));
begin
  if auth.uid() is null then return; end if;
  if s !~ '^[a-z0-9.-]{1,40}$' then s := 'other'; end if;
  update public.profiles set signup_src = s, signup_device = case when p_device in ('phone', 'pc') then p_device end
  where id = auth.uid() and signup_src is null and created_at > now() - interval '2 days';
end $$;
revoke all on function public.set_signup_source(text, text) from public;
grant execute on function public.set_signup_source(text, text) to authenticated;
