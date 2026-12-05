-- Phone remote (1.36.0, 5 Dec 2026): the phone shows the routine running on the PC and sends Pause / Next / Ready back.
-- Free for everyone (owner: the phone is the free players' stand-in for the paid in-game overlay).
-- One row per player. The PC writes its state with remote_push (and gets the newest phone command back in the same call);
-- the phone reads with remote_pull and sends with remote_send, either signed in with the same account or with the
-- 6-digit code shown on the PC (valid while the PC pushed within the last 12 hours).
create table if not exists public.remote (
  user_id uuid primary key references auth.users(id) on delete cascade,
  code text unique,
  state jsonb,
  state_at timestamptz,
  cmd jsonb,
  cmd_id int not null default 0,
  cmd_at timestamptz
);
alter table public.remote enable row level security;
revoke all on public.remote from anon, authenticated;

create or replace function public.remote_push(p_state jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); r public.remote; c text;
begin
  if u is null then return jsonb_build_object('error', 'signed_out'); end if;
  if p_state is null or length(p_state::text) > 6000 then return jsonb_build_object('error', 'bad'); end if;
  select * into r from public.remote where user_id = u;
  if r.user_id is null or r.code is null then
    loop
      c := lpad((floor(random() * 1000000))::int::text, 6, '0');
      exit when not exists (select 1 from public.remote where code = c);
    end loop;
    insert into public.remote (user_id, code, state, state_at) values (u, c, p_state, now())
      on conflict (user_id) do update set code = excluded.code, state = excluded.state, state_at = now();
  else
    update public.remote set state = p_state, state_at = now() where user_id = u;
  end if;
  select * into r from public.remote where user_id = u;
  return jsonb_build_object('code', r.code, 'cmd', r.cmd, 'cmd_id', r.cmd_id);
end $$;

-- the row a phone may use: its own account, or a valid code
create or replace function public.remote_row(p_code text)
returns public.remote language sql security definer stable set search_path = public as $$
  select * from public.remote
  where (p_code is not null and p_code ~ '^[0-9]{6}$' and code = p_code and state_at > now() - interval '12 hours')
     or (p_code is null and user_id = auth.uid())
  limit 1;
$$;
revoke all on function public.remote_row(text) from public, anon, authenticated;

create or replace function public.remote_pull(p_code text default null)
returns jsonb language plpgsql security definer stable set search_path = public as $$
declare r public.remote; nm text;
begin
  r := public.remote_row(p_code);
  if r.user_id is null then return jsonb_build_object('error', case when p_code is null then 'none' else 'code' end); end if;
  select username into nm from public.profiles where id = r.user_id;
  return jsonb_build_object('state', r.state, 'age_ms', (extract(epoch from (now() - r.state_at)) * 1000)::bigint, 'name', nm, 'cmd_id', r.cmd_id);
end $$;

create or replace function public.remote_send(p_cmd text, p_code text default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare r public.remote;
begin
  if p_cmd not in ('pause', 'resume', 'next', 'prev', 'ready', 'more') then return jsonb_build_object('error', 'bad'); end if;
  r := public.remote_row(p_code);
  if r.user_id is null then return jsonb_build_object('error', 'none'); end if;
  -- at most 2 commands a second
  if r.cmd_at is not null and r.cmd_at > now() - interval '500 milliseconds' then return jsonb_build_object('error', 'too_fast'); end if;
  update public.remote set cmd_id = cmd_id + 1, cmd = jsonb_build_object('c', p_cmd, 'id', cmd_id + 1), cmd_at = now()
    where user_id = r.user_id;
  return jsonb_build_object('ok', true, 'id', r.cmd_id + 1);
end $$;

revoke all on function public.remote_push(jsonb) from public, anon;
grant execute on function public.remote_push(jsonb) to authenticated;
grant execute on function public.remote_pull(text) to anon, authenticated;
grant execute on function public.remote_send(text, text) to anon, authenticated;
