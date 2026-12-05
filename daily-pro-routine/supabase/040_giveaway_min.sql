-- Giveaway minimum (owner, 5 Dec 2026): with fewer than min_entries entries at the end, the giveaway is cancelled
-- (no winner, button shows "Giveaway cancelled", entrants get a DM). giveaway_state() also returns min and cancelled.
alter table public.giveaways add column if not exists min_entries int not null default 10;
alter table public.giveaways add column if not exists cancelled boolean not null default false;
-- giveaway_state(): same as 039_giveaway_app.sql plus 'min' and 'cancelled' (applied as migration 040_giveaway_min).
