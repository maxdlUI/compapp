-- Map tab (6 Dec 2026, owner's draft https://claude.ai/artifact/DujeQMPCFzYS3ur8uDDr1R).
-- One drawing board per player: layers with circles, rectangles, arrows, text, pins, rulers and 280 m sight circles.
-- Saved from the PC, read live on the phone (second screen) with the same account. Only the owner reads or writes it.

create table if not exists public.map_boards (
  user_id uuid primary key references auth.users (id) on delete cascade,
  doc jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  constraint map_boards_sane check (jsonb_typeof(doc) = 'object' and pg_column_size(doc) <= 262144)
);
alter table public.map_boards enable row level security;
revoke all on public.map_boards from anon;
grant select, insert, update on public.map_boards to authenticated;
drop policy if exists "own board read" on public.map_boards;
drop policy if exists "own board insert" on public.map_boards;
drop policy if exists "own board update" on public.map_boards;
create policy "own board read" on public.map_boards for select to authenticated using ((select auth.uid()) = user_id);
create policy "own board insert" on public.map_boards for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "own board update" on public.map_boards for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
