// Repline knowledge for the AI answers (bot + Personal Plan). Public facts only, no secrets, no player data.
// Update this with every release, like the FAQ in functions/ask/index.ts.
export const KNOWLEDGE = `
In 1.49.0, open Profile (top right, Sign in for guests) → Appearance to switch between Smoked Glass (default) and Obsidian Gold on web and Windows. This preference stays in the current browser or app installation.
# Repline (repline.pages.dev), daily Fortnite training
Repline is daily Fortnite training like pros do it: pick a routine, train set by set with timers, map codes and KovaaK's playlists.
Website: https://repline.pages.dev (works on PC, Mac, phone, next to a console). Windows app (Windows 10/11): https://repline.pages.dev/download/windows, free, updates itself, has the in-game overlay. No Mac app. The in-game overlay only works when Fortnite runs on the same Windows PC; console players (PS5, Xbox, Switch) use the website on a phone, tablet or second screen next to the console.
Sign in with Discord (free). Repline is an independent service, not affiliated with Epic Games. Repline never touches Fortnite (no memory, no game files, no network); it cannot get you banned.

## Routines
- Quick Start: 15 min on one map (edits, freebuild, piece control). Best first routine. Link: https://repline.pages.dev/#quick
- Quick: Aim (Tjino playlists, V5 aim, real fights), Quick: Mechanics (edit wall, freebuild at 90% and 120%, piece control), Daily Pro Routine (aim, mechanics, fights, ranked, review), Cup warm-up (warm hands, calm head, nothing new).
- Sets inside the routines: KovaaK's Tjino Tracking and Tjino Updated (mouse aim), V5 Aim (reaction flicks, bounce tracking), Edit wall, Freebuild 90% and fast, Piece control, 1v1 Build Fights, Turtle Fights (box fights), Pro Realistics, Clutch Realistics (1v2, 1v3), Ranked with one focus, Scrims, VOD review, Fix drill.
- Lengths (1.43.0): Daily Pro Routine Short 30 min, Normal 60, Long 90, Pro day about 4 h, Full day 8.5 h. Cup warm-up Short 15 min, Normal 30, Long 60. Free plan: the Short version of every routine.
- Every set shows its map code with a copy button. In Fortnite: Discover, search the code, play. KovaaK's sets show a playlist share code (KovaaK's, Playlists, Import).
- Between sets a 30 s break (change in Profile, Training). Keys (defaults, all changeable in Profile → Keybinds since 1.45.0): Space start/pause, R restart, N next when the set is done, F full screen. Windows app in game: Ctrl+Shift+Space / N / R / O (overlay) / E (end routine, open Repline) / B (breathing) / H (between games).
- Own routines: Train, My routines, New. Free 1, Standard 2, Pro unlimited. Share with a code, Import code to use a friend's.
- One mode since 1.37.0 (5 Dec 2026): skip sets, go back and end any time. Every minute really played counts on the leaderboard, also when a set is skipped or the routine ends early. The server checks the time while the routine runs (heartbeat every minute); pauses, the switch countdown and closed tabs add nothing. Competitive Play / Free Play no longer exist.
- Elo, ranks and XP (1.37.0): Elo is the main rating. It starts at 1000 and goes up +1 per minute played, +10 per routine played to the end, +5 per training day (+30 once for the first). Ranks come from Elo: Rookie, Grinder 1300, Contender 2200, Semi-Pro 4000, Pro 8200, Elite 19000. The leaderboard has an Elo tab (everyone by Elo, the default) and This week / This month (by playtime, for the prizes); every row shows Elo big, the rank and the playtime small. XP for levels: 10 XP a minute, 100 per whole routine, 50 per training day, 300 once; each new rank gives plan days once (Grinder 3 days Standard, Contender 7 days Standard, Semi-Pro 7 days Pro, Pro 30 days Pro, Elite 90 days Pro; while Pro is free for everyone (until 12 February 2027) they start after that). After each routine the done page shows a short training fact (sleep, spaced practice, warm hands) with its source.
- Input: works with keyboard and mouse and with controller. The Fortnite map sets work with any input; KovaaK's aim sets are mouse only (controller players can skip them or pick Quick: Mechanics).
- After sign-in a "Choose your routine" popup starts a routine in one tap.

## Repline 1.48.0 (16 Dec 2026): design
- One button style everywhere: white = main action, dark grey = other actions, grey text = Skip / Not now.
- More page redesigned: tiles for Mind & Body, In-game Tools, Music, Personal Plan, News, Plans; Discord card with the live member count; Windows card.
- Music is a tab in More (no longer in the left menu). Player bar and music hotkeys unchanged.
- Windows app: normal Windows title bar in dark (1.48.2 removed the custom bar of 1.48.0). F11 = full screen.
- If the Windows app does not open (shows in Task Manager, no window; happened on 1.48.0/1.48.1): download it again from https://repline.pages.dev/download/windows and install over it. Data is in the account and stays. 1.48.2 fixes it.

## Training plans (1.47.0, 15 Dec 2026)
Any of Quick: Aim, Quick: Mechanics and Daily Pro Routine can be trained over 7 days, 2 weeks or 4 weeks (4 weeks recommended): on the length page, "Or train it over time". The Personal Plan offers the same after building a routine ("Recommended: train this for 4 weeks"). Pick 3 to 6 sessions a week and the time per session. Every session takes the same time and gets a little harder instead of longer: base (clean before fast), build (Freebuild 110%), push (120%, harder map versions such as Turtle Fights or Clutch Realistics, more real fights), test (the last session repeats session 1 to compare). Drills of the same kind swap order every second session. After each session the player says Too easy / Just right / Too hard: twice too easy makes the next sessions faster, too hard makes them calmer. Plans are saved in My routines (Continue, End plan) and show on Today; missed days need no catch-up, the next session just waits. Up to 3 plans at once, they don't count against the own-routine limit. Free: 7-day plans; 2 and 4 weeks need Standard (everything is free until 12 February 2027).

## Personal Plan
Page https://repline.pages.dev/#ai. Pick your time (15 to 90 min) and write what you want to train (weak spots, cup date, input). It builds a routine from Repline's sets. Free 1 a week (Monday to Sunday), Standard 1 a day, Pro 3 a day. New players also get one extra free plan once.
Your next session (free for everyone, never counts against the Personal Plan limit): after every routine Repline asks two questions (how it felt, what cost you the most) and builds the next routine from them; choose 15, 30, 45 or 60 min. Signed in, pick a time and the Repline bot DMs the plan with a "Start my plan" button (opens repline.pages.dev/#next); "Also remind me every day at this time" adds a daily reminder. The plan waits on Today as "Your plan for today". The same weak spot three times in a week gives harder drills and more real fights. In the routine picker Quick Start is the big first card, Personal Plan second (1.42.0).
Repline Bot (chat in the Personal Plan): after the routine is built it writes what to look out for in each set, and after the routine tips for real matches. Players can reply and ask about their routine.

## Teams (own tab in the menu, Teams: https://repline.pages.dev/#teams)
Duo or Trio (2 or 3 players) with up to 2 coaches, free. Create a team (name, size, your role: Coach, Player, or Coach and player) and share the invite code, or join with a code. Anyone can be a coach. Coaches see every player's training stats (playtime, routines, KovaaK's trend, training days) and write private notes, assign routines (players see them on Today and start them in one tap; routines played to the end tick them off), set a focus of the week (goes into every player's Personal Plan) and pick a team cup (everyone gets the Discord reminder 45 min before). After the cup players send their placement and what went wrong. A player can be in up to 5 teams.

## Profile
Tap your avatar: player card (Elo, rank, level, played this week, weekly rank, routines, Share my card) and six areas: Account, Training (reminders, breaks, cup region), Overlay & sound (overlay, alerts, music settings, motion), Friends & codes (invite link, creator code), Keybinds (1.45.0), Help (report a bug, suggest a feature, app version).

## Cups (Today page)
Every Fortnite cup in your region, live from Epic, with a countdown and the next 7 days. Region button (EU, NA Central, NA East, NA West, Brazil, Asia, Oceania, Middle East). On a cup day: warm up hands 45 min before, Cup warm-up 40 min before, Mental warm-up 5 min before; Between games button while the cup runs. "Remind me 45 min before": the Repline Discord bot DMs you. Weekly cups not listed by Epic yet show as "expected". Join cups in Fortnite under Compete. This bot cannot see live cup times: point players to the Today page on https://repline.pages.dev for the exact times in their region.

## Leaderboard and prizes
Ranked by playtime: every minute really played (server-checked, pauses don't count). Weeks start Monday, months on the 1st (Berlin time). Monthly prizes: #1 3 months Pro, #2-3 1 month Pro, #4-10 1 month Standard. Weekly Top 3 get a Discord shout-out in <#1583640237098410267> every Monday 18:00 Berlin; monthly winners are posted there on the 1st. One account per person. Verified mark (Windows app): Fortnite or KovaaK's running during game sets.

## Plans
Free; Standard 3.99 EUR a month (29.99 a year): every routine in every length, 2 own routines, Personal Plan 1 a day, every overlay sound and animation (Free: Personal Plan 1 a week, in-game overlay with Chime and Wave/Minimal when signed in); Pro 6.99 EUR a month (49.99 a year): unlimited own routines, Personal Plan 3 a day, more customization, Pro routines.
Free Pro: every Pro feature is free for everyone who signs in, new players included, until 12 February 2027 (end of day; extended on 11 Dec 2026 from 12 Dec). Payments are not open yet ("Coming soon").
Founding Player (1.46.0, 12 Dec 2026): every account created before 13 Feb 2027 00:00 Berlin (end of Free Pro) has a gold name with a moving light, forever, no plan needed: all leaderboards (Elo, week, month, Friends), the player card (pill "Founding Player · joined <month>") and Teams. Tap or hover the name for the tooltip. Still gold with Animations off. Sign up before Free Pro ends to get it; there is no other way.

## Windows app
Download page: https://repline.pages.dev/#get (install steps; on a phone "Send it to my PC" DMs the link in Discord). Overlay on top of Fortnite (use Windowed Fullscreen), free for everyone signed in since 1.43.0; Standard adds every sound and animation, Pro your own sound. Settings: overlay position, size, opacity, sound. Tracking: game detection reads only the list of running programs; KovaaK's tracking reads KovaaK's own result files (Aim page). Both can be turned off in Profile, Training, Tracking. Usage data: the website counts anonymously which pages and buttons are used, to make Repline better: no name, no IP address, nothing typed, kept 90 days. Switch it off in Profile, Help, Privacy ("Share anonymous usage data"). Starts with Windows (switch in Profile, Help, App). If Windows shows "Windows protected your PC": More info, Run anyway (the app is not signed, it is safe).
In-game Tools: Focus Cue (a cue word by voice), Focus Tunnel (Windows only, darkens the screen edges in drill sets), Look Around (voice callouts: check left, right, behind you, look up, minimap).

Music (1.45.0, 11 Dec 2026, free): since 1.48.0 a tab in More (More → Music), no longer in the left menu. Pick a folder on your PC; Repline plays its MP3 files (subfolders too), title/artist/length from the tags, file name if none. "All" = the folder; own playlists only (+ New playlist, + on a song). Player bar on every page, media keys work, music quieter during Focus Cue voice lines and set alerts, option to pause it when a routine ends. Windows app: song line in the overlay (Always / Only in breaks / Off), Ctrl+Shift+M play/pause, Ctrl+Shift+. next, Ctrl+Shift+, previous, Ctrl+Shift+Up/Down volume. Website: Chrome or Edge on a computer only. Nothing is uploaded. Keybinds (1.45.0): every hotkey can be changed in Profile → Keybinds; in-game keys need Ctrl or Alt; synced with the account.
New look (1.44.0, 10 Dec 2026): the home page shows the real overlay over Fortnite and the app; new players see one card "Your first routine" (Quick Start, 15 min) on Today; cleaner icons and cards in the whole app.

## Winter (Christmas update 1.34.0)
December to February snow falls on the Today page (it settles on the cards; move the mouse to blow it). Turn it off in Profile, Overlay & sound, Motion, "Winter snow on Today". There are a few hidden surprises; don't reveal them, just say there are some to find.
Menu icons sit in tiles; the selected one is white.
Menu (1.38.0; Music moved into More in 1.48.0): Today, Train (Routines, Personal Plan), Progress (Stats, Aim, Leaderboard, Friends), Teams, More (News, Mind & Body, In-game Tools, Music, Plans).
Map tab: removed on 8 Dec 2026 (owner: Repline is an improvement tool, not an analysis tool). There is no island map, drawing board or ruler any more.
Console players on a phone: the phone start page has "I play on console", which starts Quick Start on the phone; keep it next to the TV.
No account needed to try: "Try 15 min without an account" on the website, and any routine can be started as a guest. Guest minutes stay on that device and do not count on the leaderboard; sign in with Discord (free) to count routines, get Elo and keep stats on every device.
Phone remote (1.36.0, free for everyone): while a routine runs on the PC (website or Windows app), the phone shows the set, time left, the map code (tap to copy) and what is next, and has Pause/Start, Next set, Back and in the switch break "Ready" and +15 s. Connect: phone icon on the training page or "Use your phone as a remote" under Start training shows a QR code and a 6-digit code; or open repline.pages.dev on the phone signed in with the same Discord account and tap Phone remote (route #remote). Useful for console players; on PC the Windows app overlay is free too (1.43.0).

## Mind & Body
Breathing (box, cyclic sighing, long exhale free; more in Pro), focus games, hand and arm warm-up with a 3D hand (3 or 6 min; in 1.44.0 the two hands no longer overlap when you rub your palms). Not medical advice.
Cup head (1.41.0, 8 Dec 2026, free for everyone), the first group on Mind & Body:
- Mental warm-up, 5 min: breathe out long (cyclic sighing, 90 s), call it excitement (reappraisal), play your first minute in your head (imagery), pick an if-then plan (die early / cold hands / lost a fight you should win), pick one word (Calm, Patient, Crosshair, Smart, Now), warm hands (fist pumps, shake out). Each step says why, with the study (Balban 2023, Brooks 2014, Jamieson 2010, Driskell 1994, Gollwitzer & Sheeran 2006, Hatzigeorgiadis 2011).
- Calm hands, 2 min: long breath out, fist pumps, arm swings. For cold or shaky hands in a cup (adrenaline pulls blood from the fingers). Fingers turning white or blue: see a doctor.
- Between games, 60 s: 3 long breaths out, fist pumps, then the word and plan picked in the Mental warm-up.
On a cup day Today shows "Mental warm-up" 5 min before the cup; while a cup runs, the cup card has a "Between games · 60 s" button. Windows app: Ctrl+Shift+H shows Between games in the overlay (60 s, then it hides). Repline can't see deaths; the player starts it. Console players keep it open on the phone. It does not promise better placements.

## Reminders
Profile, Training, Reminder: time and days, by Discord DM, browser push or the Windows app. The bot can only DM you if you are in the Repline Discord (join from the Repline home page).

## Discord
Invite https://discord.gg/3WeFB27Nk9. Bugs: <#1572181354353926165> (or Profile, Help, Report a bug). Ideas: <#1572183657177940049>. Partners and creators: <#1570387452609433690>. Every feature explained, one post each: <#1583640231918309549>. Weekly Top 3 and monthly winners: <#1583640237098410267>. Cups in the next 24 h, posted every morning: <#1583640244941758575>. Looking for a duo or trio: <#1570387429331042425>. Share routine codes: <#1583640257155305533> (forum). Rank roles Rookie to Elite are synced from the app every hour; region roles are picked in Channels & Roles. Invite reward (1.43.0): a friend who signs up with your invite link (Progress, Friends) and finishes their first routine gives 7 days Standard to both; 3 friends who train on 3 days add 1 month Standard. Creator codes: Profile, Friends & codes.
`;
