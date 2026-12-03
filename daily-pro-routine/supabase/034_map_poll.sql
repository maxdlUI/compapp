-- Map poll (owner, 3 Dec 2026): would players use a Repline map with every chest, ammo box and vault,
-- and would they chip in to a map fund? Runs 48 h on the website (Today card) and in Discord (native poll).
-- One vote per signed-in player, can be changed until the end. Table closed; only the RPCs below.

create table if not exists public.poll_votes (
  poll text not null check (poll in ('map')),
  user_id uuid not null references auth.users (id) on delete cascade,
  answer int not null check (answer between 1 and 4),
  voted_at timestamptz not null default now(),
  primary key (poll, user_id)
);
alter table public.poll_votes enable row level security;
revoke all on public.poll_votes from anon, authenticated;

create or replace function private.poll_ends(p_poll text) returns timestamptz
language sql immutable as $$ select case p_poll when 'map' then timestamptz '2026-12-05 20:30:00+00' end $$;

create or replace function public.poll_state(p_poll text) returns jsonb
language sql security definer set search_path = public, private stable as $$
  select jsonb_build_object(
    'ends', private.poll_ends(p_poll),
    'open', now() < private.poll_ends(p_poll),
    'mine', (select answer from public.poll_votes where poll = p_poll and user_id = auth.uid()),
    'total', (select count(*) from public.poll_votes where poll = p_poll),
    'counts', (select jsonb_agg(coalesce(c, 0) order by a) from generate_series(1, 4) a
               left join (select answer, count(*) c from public.poll_votes where poll = p_poll group by answer) v on v.answer = a))
  where private.poll_ends(p_poll) is not null;
$$;

create or replace function public.poll_vote(p_poll text, p_answer int) returns jsonb
language plpgsql security definer set search_path = public, private as $$
begin
  if auth.uid() is null then raise exception 'sign_in'; end if;
  if private.poll_ends(p_poll) is null or now() >= private.poll_ends(p_poll) then raise exception 'closed'; end if;
  if p_answer not between 1 and 4 then raise exception 'bad_answer'; end if;
  insert into public.poll_votes (poll, user_id, answer) values (p_poll, auth.uid(), p_answer)
  on conflict (poll, user_id) do update set answer = excluded.answer, voted_at = now();
  return public.poll_state(p_poll);
end $$;

revoke all on function public.poll_state(text), public.poll_vote(text, int) from public, anon;
grant execute on function public.poll_state(text), public.poll_vote(text, int) to authenticated;
revoke all on function private.poll_ends(text) from public, anon, authenticated;
