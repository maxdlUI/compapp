-- Teams and coaches (Windows 1.33.0, 2 Dec 2026, owner's design https://claude.ai/artifact/4b3Ghy25GGXHVjjjaWTkC6).
-- A team is a Duo or Trio (2 or 3 players) with up to 2 coaches. Anyone can create or join one, free.
-- Roles: coach, player, or both (counts as a player and a coach). Joining shares your stats with the team's coaches.
-- Coaches: see every player's stats, assign routines, write notes (only coaches see them), set a focus of the week
-- (goes into each player's Personal Plan) and a team cup (everyone gets the 45-min reminder). Players: see their
-- tasks and send a short review after a cup. All access goes through the RPCs below; the tables are closed.

create table if not exists public.teams (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(btrim(name)) between 2 and 32),
  size int not null check (size in (2, 3)),
  code text not null unique check (code ~ '^[A-Z0-9]{4}-[A-Z0-9]{4}$'),
  focus text check (focus is null or focus in ('edits','building','piece_control','aim','fights','box_fights','endgame','game_sense','ranked','calm')),
  focus_note text check (focus_note is null or char_length(focus_note) <= 120),
  focus_at timestamptz,
  cup_window text check (cup_window is null or char_length(cup_window) <= 120),
  created_by uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now()
);
create table if not exists public.team_members (
  team_id uuid not null references public.teams (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  role text not null check (role in ('coach', 'player', 'both')),
  joined_at timestamptz not null default now(),
  primary key (team_id, user_id)
);
create index if not exists team_members_user on public.team_members (user_id);
create table if not exists public.team_tasks (
  id bigint generated always as identity primary key,
  team_id uuid not null references public.teams (id) on delete cascade,
  goal text not null check (char_length(goal) <= 40),
  len text not null check (char_length(len) <= 20),
  title text not null check (char_length(title) between 1 and 60),
  times int not null check (times between 1 and 14),
  due date not null,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now()
);
create table if not exists public.team_notes (
  id bigint generated always as identity primary key,
  team_id uuid not null references public.teams (id) on delete cascade,
  player_id uuid not null references auth.users (id) on delete cascade,
  coach_id uuid references auth.users (id) on delete set null,
  body text not null check (char_length(btrim(body)) between 1 and 400),
  created_at timestamptz not null default now()
);
create table if not exists public.team_reviews (
  team_id uuid not null references public.teams (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  cup_window text not null check (char_length(cup_window) <= 120),
  place int check (place is null or place between 1 and 5000),
  tags text[] not null default '{}' check (coalesce(array_length(tags, 1), 0) <= 6),
  note text check (note is null or char_length(note) <= 200),
  created_at timestamptz not null default now(),
  primary key (team_id, user_id, cup_window)
);
alter table public.teams enable row level security;
alter table public.team_members enable row level security;
alter table public.team_tasks enable row level security;
alter table public.team_notes enable row level security;
alter table public.team_reviews enable row level security;
revoke all on public.teams, public.team_members, public.team_tasks, public.team_notes, public.team_reviews from anon, authenticated;

-- helpers (not callable through the API)
create or replace function public.team_role(t uuid, u uuid)
returns text language sql stable security definer set search_path = public as
$$ select role from public.team_members where team_id = t and user_id = u $$;
create or replace function public.is_team_coach(t uuid, u uuid)
returns boolean language sql stable security definer set search_path = public as
$$ select coalesce((select role in ('coach', 'both') from public.team_members where team_id = t and user_id = u), false) $$;
revoke execute on function public.team_role(uuid, uuid) from public, anon, authenticated;
revoke execute on function public.is_team_coach(uuid, uuid) from public, anon, authenticated;

create or replace function public.team_room(t uuid, r text)
returns boolean language sql stable security definer set search_path = public as $$
  select case
    when r = 'coach' then (select count(*) from public.team_members where team_id = t and role in ('coach', 'both')) < 2
    when r = 'player' then (select count(*) from public.team_members where team_id = t and role in ('player', 'both')) < (select size from public.teams where id = t)
    else (select count(*) from public.team_members where team_id = t and role in ('coach', 'both')) < 2
     and (select count(*) from public.team_members where team_id = t and role in ('player', 'both')) < (select size from public.teams where id = t)
  end $$;
revoke execute on function public.team_room(uuid, text) from public, anon, authenticated;

-- create: returns the team id and invite code. A player can be in at most 5 teams.
create or replace function public.team_create(p_name text, p_size int, p_role text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); t uuid; c text; tries int := 0;
begin
  if me is null then return jsonb_build_object('error', 'sign_in'); end if;
  if p_role not in ('coach', 'player', 'both') or p_size not in (2, 3) then return jsonb_build_object('error', 'bad_input'); end if;
  if char_length(btrim(coalesce(p_name, ''))) not between 2 and 32 then return jsonb_build_object('error', 'bad_name'); end if;
  if (select count(*) from public.team_members where user_id = me) >= 5 then return jsonb_build_object('error', 'too_many'); end if;
  if (select count(*) from public.teams where created_by = me and created_at > now() - interval '1 day') >= 5 then return jsonb_build_object('error', 'too_soon'); end if;
  loop
    c := upper(substr(md5(random()::text), 1, 4)) || '-' || upper(substr(md5(random()::text), 1, 4));
    exit when not exists (select 1 from public.teams where code = c) or tries > 5;
    tries := tries + 1;
  end loop;
  insert into public.teams (name, size, code, created_by) values (btrim(p_name), p_size, c, me) returning id into t;
  insert into public.team_members (team_id, user_id, role) values (t, me, p_role);
  return jsonb_build_object('id', t, 'code', c);
end $$;

create or replace function public.team_join(p_code text, p_role text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); t uuid;
begin
  if me is null then return jsonb_build_object('error', 'sign_in'); end if;
  if p_role not in ('coach', 'player', 'both') then return jsonb_build_object('error', 'bad_input'); end if;
  select id into t from public.teams where code = upper(btrim(coalesce(p_code, '')));
  if t is null then return jsonb_build_object('error', 'not_found'); end if;
  if exists (select 1 from public.team_members where team_id = t and user_id = me) then return jsonb_build_object('id', t, 'already', true); end if;
  if (select count(*) from public.team_members where user_id = me) >= 5 then return jsonb_build_object('error', 'too_many'); end if;
  if not public.team_room(t, p_role) then return jsonb_build_object('error', 'full'); end if;
  insert into public.team_members (team_id, user_id, role) values (t, me, p_role);
  return jsonb_build_object('id', t);
end $$;

-- leave; the last member leaving deletes the team
create or replace function public.team_leave(p_team uuid)
returns jsonb language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid();
begin
  delete from public.team_members where team_id = p_team and user_id = me;
  if not exists (select 1 from public.team_members where team_id = p_team) then delete from public.teams where id = p_team; end if;
  return jsonb_build_object('ok', true);
end $$;

-- a coach removes a member
create or replace function public.team_kick(p_team uuid, p_user uuid)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if not public.is_team_coach(p_team, auth.uid()) or p_user = auth.uid() then return jsonb_build_object('error', 'not_coach'); end if;
  delete from public.team_members where team_id = p_team and user_id = p_user;
  return jsonb_build_object('ok', true);
end $$;

-- my teams (for the tab, the Today card and the Personal Plan)
create or replace function public.my_teams()
returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', t.id, 'name', t.name, 'size', t.size, 'role', m.role, 'focus', t.focus, 'focus_note', t.focus_note,
    'cup_window', t.cup_window,
    'tasks', (select coalesce(jsonb_agg(jsonb_build_object('id', k.id, 'goal', k.goal, 'len', k.len, 'title', k.title, 'times', k.times, 'due', k.due,
        'done', (select count(*) from public.routine_runs r where r.user_id = auth.uid() and r.goal = k.goal and r.counted and r.started_at >= k.created_at and r.day <= k.due)) order by k.due), '[]'::jsonb)
      from public.team_tasks k where k.team_id = t.id and k.due >= current_date)) order by m.joined_at), '[]'::jsonb)
  from public.team_members m join public.teams t on t.id = m.team_id where m.user_id = auth.uid() $$;

-- the team page. Coaches get every player's stats and the notes; players get the team list, tasks, focus and cup.
create or replace function public.team_view(p_team uuid)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare me uuid := auth.uid(); my text; coach boolean; wk date := (date_trunc('week', (now() at time zone 'Europe/Berlin')::date))::date; out jsonb;
begin
  my := public.team_role(p_team, me);
  if my is null then return jsonb_build_object('error', 'not_member'); end if;
  coach := my in ('coach', 'both');
  select jsonb_build_object(
    'id', t.id, 'name', t.name, 'size', t.size, 'code', t.code, 'role', my, 'focus', t.focus, 'focus_note', t.focus_note,
    'cup', (select jsonb_build_object('window_id', c.window_id, 'name', c.name, 'region', c.region, 'starts_at', c.starts_at, 'ends_at', c.ends_at, 'image', c.image)
            from public.cups c where c.window_id = t.cup_window),
    'members', (select coalesce(jsonb_agg(jsonb_build_object(
        'id', m.user_id, 'name', p.username, 'avatar', p.avatar_url, 'role', m.role, 'me', m.user_id = me,
        'week_min', (select coalesce(sum(d.minutes), 0) from public.training_days d where d.user_id = m.user_id and d.day >= wk),
        'week_routines', (select count(*) from public.routine_runs r where r.user_id = m.user_id and r.counted and r.day >= wk),
        'days', (select coalesce(jsonb_agg(d.day order by d.day), '[]'::jsonb) from public.training_days d where d.user_id = m.user_id and d.day >= wk and (d.minutes > 0 or d.routines > 0)),
        'last_day', (select max(r.day) from public.routine_runs r where r.user_id = m.user_id and r.counted),
        'stats', case when coach then jsonb_build_object(
          'month_min', (select coalesce(sum(d.minutes), 0) from public.training_days d where d.user_id = m.user_id and d.day >= date_trunc('month', now())::date),
          'all_routines', (select count(*) from public.routine_runs r where r.user_id = m.user_id and r.counted),
          'plans_week', (select count(*) from public.coach_uses u where u.user_id = m.user_id and u.day >= wk),
          'aim_week', (select count(*) from public.aim_scores a where a.user_id = m.user_id and a.played_at >= now() - interval '7 days'),
          'acc_now', (select round(avg(a.acc)::numeric, 1) from public.aim_scores a where a.user_id = m.user_id and a.played_at >= now() - interval '7 days'),
          'acc_before', (select round(avg(a.acc)::numeric, 1) from public.aim_scores a where a.user_id = m.user_id and a.played_at >= now() - interval '35 days' and a.played_at < now() - interval '7 days'),
          'top_routines', (select coalesce(jsonb_agg(x), '[]'::jsonb) from (select r.goal, count(*) n from public.routine_runs r where r.user_id = m.user_id and r.counted and r.day >= current_date - 28 group by r.goal order by 2 desc limit 3) x)
        ) end,
        'notes', case when coach then (select coalesce(jsonb_agg(jsonb_build_object('id', n.id, 'body', n.body, 'at', n.created_at, 'by', (select username from public.profiles where id = n.coach_id)) order by n.created_at desc), '[]'::jsonb)
                                       from public.team_notes n where n.team_id = t.id and n.player_id = m.user_id) end
      ) order by m.role = 'coach', m.joined_at), '[]'::jsonb)
      from public.team_members m join public.profiles p on p.id = m.user_id where m.team_id = t.id),
    'tasks', (select coalesce(jsonb_agg(jsonb_build_object('id', k.id, 'goal', k.goal, 'len', k.len, 'title', k.title, 'times', k.times, 'due', k.due,
        'done', (select coalesce(jsonb_object_agg(m.user_id, (select count(*) from public.routine_runs r where r.user_id = m.user_id and r.goal = k.goal and r.counted and r.started_at >= k.created_at and r.day <= k.due)), '{}'::jsonb)
                 from public.team_members m where m.team_id = t.id and m.role in ('player', 'both'))) order by k.due), '[]'::jsonb)
      from public.team_tasks k where k.team_id = t.id and k.due >= current_date - 7),
    'reviews', (select coalesce(jsonb_agg(jsonb_build_object('user', v.user_id, 'cup_window', v.cup_window, 'place', v.place, 'tags', v.tags, 'note', v.note, 'at', v.created_at) order by v.created_at desc), '[]'::jsonb)
      from (select * from public.team_reviews where team_id = t.id order by created_at desc limit 30) v)
  ) into out from public.teams t where t.id = p_team;
  return out;
end $$;

create or replace function public.team_task_add(p_team uuid, p_goal text, p_len text, p_title text, p_times int, p_due date)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if not public.is_team_coach(p_team, auth.uid()) then return jsonb_build_object('error', 'not_coach'); end if;
  if p_due < current_date or p_due > current_date + 60 then return jsonb_build_object('error', 'bad_date'); end if;
  if (select count(*) from public.team_tasks where team_id = p_team and due >= current_date) >= 10 then return jsonb_build_object('error', 'too_many'); end if;
  insert into public.team_tasks (team_id, goal, len, title, times, due, created_by) values (p_team, left(p_goal, 40), left(p_len, 20), left(btrim(p_title), 60), greatest(1, least(14, p_times)), p_due, auth.uid());
  return jsonb_build_object('ok', true);
end $$;
create or replace function public.team_task_del(p_task bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  delete from public.team_tasks k where k.id = p_task and public.is_team_coach(k.team_id, auth.uid());
  return jsonb_build_object('ok', true);
end $$;

create or replace function public.team_note_add(p_team uuid, p_player uuid, p_body text)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if not public.is_team_coach(p_team, auth.uid()) or public.team_role(p_team, p_player) is null then return jsonb_build_object('error', 'not_coach'); end if;
  if (select count(*) from public.team_notes where team_id = p_team and player_id = p_player) >= 50 then return jsonb_build_object('error', 'too_many'); end if;
  insert into public.team_notes (team_id, player_id, coach_id, body) values (p_team, p_player, auth.uid(), left(btrim(p_body), 400));
  return jsonb_build_object('ok', true);
end $$;
create or replace function public.team_note_del(p_note bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  delete from public.team_notes n where n.id = p_note and public.is_team_coach(n.team_id, auth.uid());
  return jsonb_build_object('ok', true);
end $$;

create or replace function public.team_focus_set(p_team uuid, p_focus text, p_note text)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if not public.is_team_coach(p_team, auth.uid()) then return jsonb_build_object('error', 'not_coach'); end if;
  update public.teams set focus = nullif(p_focus, ''), focus_note = nullif(left(btrim(coalesce(p_note, '')), 120), ''), focus_at = now() where id = p_team;
  return jsonb_build_object('ok', true);
end $$;

-- team cup: every member gets the "45 min before" Discord reminder (030_cup_reminders.sql)
create or replace function public.team_cup_set(p_team uuid, p_window text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare c record;
begin
  if not public.is_team_coach(p_team, auth.uid()) then return jsonb_build_object('error', 'not_coach'); end if;
  if p_window is null or p_window = '' then update public.teams set cup_window = null where id = p_team; return jsonb_build_object('ok', true); end if;
  select window_id, name, starts_at into c from public.cups where window_id = p_window and starts_at > now() + interval '5 minutes';
  if not found then return jsonb_build_object('error', 'not_listed'); end if;
  update public.teams set cup_window = c.window_id where id = p_team;
  insert into public.cup_reminders (user_id, window_id, name, starts_at)
    select m.user_id, c.window_id, c.name, c.starts_at from public.team_members m join public.profiles p on p.id = m.user_id
    where m.team_id = p_team and p.discord_id is not null
    on conflict (user_id, window_id) do nothing;
  return jsonb_build_object('ok', true);
end $$;

create or replace function public.team_review_send(p_team uuid, p_window text, p_place int, p_tags text[], p_note text)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if public.team_role(p_team, auth.uid()) is null then return jsonb_build_object('error', 'not_member'); end if;
  insert into public.team_reviews (team_id, user_id, cup_window, place, tags, note)
    values (p_team, auth.uid(), left(coalesce(p_window, 'cup'), 120), case when p_place between 1 and 5000 then p_place end,
            (select coalesce(array_agg(left(x, 24)), '{}') from (select unnest(coalesce(p_tags, '{}')) x limit 6) s), nullif(left(btrim(coalesce(p_note, '')), 200), ''))
  on conflict (team_id, user_id, cup_window) do update set place = excluded.place, tags = excluded.tags, note = excluded.note, created_at = now();
  return jsonb_build_object('ok', true);
end $$;

revoke all on function public.team_create(text, int, text), public.team_join(text, text), public.team_leave(uuid), public.team_kick(uuid, uuid),
  public.my_teams(), public.team_view(uuid), public.team_task_add(uuid, text, text, text, int, date), public.team_task_del(bigint),
  public.team_note_add(uuid, uuid, text), public.team_note_del(bigint), public.team_focus_set(uuid, text, text), public.team_cup_set(uuid, text),
  public.team_review_send(uuid, text, int, text[], text) from public, anon;
grant execute on function public.team_create(text, int, text), public.team_join(text, text), public.team_leave(uuid), public.team_kick(uuid, uuid),
  public.my_teams(), public.team_view(uuid), public.team_task_add(uuid, text, text, text, int, date), public.team_task_del(bigint),
  public.team_note_add(uuid, uuid, text), public.team_note_del(bigint), public.team_focus_set(uuid, text, text), public.team_cup_set(uuid, text),
  public.team_review_send(uuid, text, int, text[], text) to authenticated;
