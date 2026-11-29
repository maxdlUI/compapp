-- News tab (Windows 1.29.0, 29 Nov 2026): one post per release with a screenshot.
-- Everyone can read (also visitors), nobody writes through the API; posts are added with SQL after a release.
-- Which posts a player has seen is kept in their synced settings (settings.newsSeen = highest id seen).

create table if not exists public.news_posts (
  id serial primary key,
  version text not null check (char_length(version) <= 20),
  posted_on date not null default current_date,
  title text not null check (char_length(title) <= 80),
  body text not null check (char_length(body) <= 600),
  points text[] not null default '{}' check (coalesce(array_length(points, 1), 0) <= 8),
  image text check (image is null or image ~ '^https://repline\.pages\.dev/news/[a-z0-9-]+\.(webp|jpg|png)$'),
  cta_label text check (cta_label is null or char_length(cta_label) <= 40),
  cta_href text check (cta_href is null or cta_href ~ '^#[a-z0-9=._-]*$'),
  created_at timestamptz not null default now()
);

alter table public.news_posts enable row level security;
drop policy if exists news_read on public.news_posts;
create policy news_read on public.news_posts for select to anon, authenticated using (true);
revoke insert, update, delete on public.news_posts from anon, authenticated;
grant select on public.news_posts to anon, authenticated;

insert into public.news_posts (version, posted_on, title, body, points, image, cta_label, cta_href) values
('1.24.0', '2026-11-27', 'Competitive Play or Free Play',
 'Before every routine you pick a mode. Competitive Play counts on the leaderboard. Free Play lets you skip, go back and end any time.',
 array['Free Play is free for everyone', 'Competitive Play is checked by the server', 'Your pick is remembered'],
 'https://repline.pages.dev/news/1-24-modes.webp', 'Pick a routine', '#goal'),
('1.26.0', '2026-11-28', 'Your first routine in one tap',
 'New players start right away: one button, Quick Start, 15 minutes, and it counts. After every routine you can share a card of your week.',
 array['“Start now” in the welcome', 'Share card after every routine and in Stats', 'Your invite link is on every card'],
 'https://repline.pages.dev/news/1-26-start.webp', 'Start Quick Start', '#quick'),
('1.27.0', '2026-11-28', 'Focus Cue speaks now',
 'Focus Cue and Look Around use real recorded voices instead of the robot voice. Pick Energetic, Calm or Clear.',
 array['Every cue word and “Lock in” plan recorded', 'Look Around: left, right, behind you, up, minimap', 'Works in the Windows overlay too'],
 'https://repline.pages.dev/news/1-27-voices.webp', 'Try Focus Cue', '#cue'),
('1.28.0', '2026-11-28', 'The fixes you asked for',
 'You told us in #report-a-bug, we fixed it. Your settings stay, you stay signed in, and the leaderboard counts from the day you sign up.',
 array['Animations and other settings no longer reset after a restart', 'You stay signed in on the website', 'The leaderboard counts from day one', 'Footer links open in your browser from the Windows app'],
 'https://repline.pages.dev/news/1-28-fixes.webp', 'Open the leaderboard', '#board');
