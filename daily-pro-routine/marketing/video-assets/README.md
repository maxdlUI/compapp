# Repline video assets

Only material and facts. No style rules: look, cut, text, sound and pace are open. State: 23 Dec 2026, app 1.55.0.
Older folders in `marketing/` (video-kit, chatgpt-handoff, brand-assets, finished videos) use the old style, the old logo or the old app design. Don't use them as a template or a source.

## Files
- `logo/`: tile and transparent, SVG + PNG
- `app-desktop/`: Today, Routines, Personal Plan, Training timer, Crosshair, Mentality, Hand warm-up (2160x1350)
- `app-phone/`: Today, Routines, Personal Plan, Training timer, Mentality, Hand warm-up (1170x2532)
- `overlay/`: the in-game timer on transparent background (running, last seconds, set done; Smoked Glass and Obsidian Gold). Lay it over gameplay.
- `map/`: map code card and a frame from the Turtle Fights map

For moving app shots, record the real app: `python3 tools/build_app.py`, `python3 -m http.server 8765 -d app` (from `daily-pro-routine/`), then Playwright with `serviceWorkers:'block'`. `#quick` opens Quick Start.

## Gameplay (owner's clips, 2560x1440, 60 fps, about 40 s each)
Drive folder: https://drive.google.com/drive/folders/1KCF67b-cqe3pzWcShbgTU3V77y6z_chZ
Download: `curl -L "https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t" -o clip.mp4` (about 120 MB each, not in git)

| Clip | id | What it shows |
|---|---|---|
| 1 | 1Hu-NrTsxh-GVwLRzJUUUZsOoPy5_XWYd | Building and editing in the air, pink outfit |
| 2 | 1PydmG_vIa-8W_JPOX0asOXnDEQ0TIMeR | Pro Realistics, scoreboard and barrier, black outfit |
| 3 | 1uE9g3UBJo7_XBnikMJCsV9EbozbqBViS | Pro Realistics, box fight and edits, black outfit |
| 4 | 16KzL74OkKffkl_tJX7QSyutJ1r5dgaUk | Building and editing, pink outfit |
| 5 | 112BEewgbWog6BDWJoLtrNggLhbka5uP5 | Realistics, build fight, pink outfit |
| 6 | 1dC-tXiv_Mlt_DKz3STn_FrOWBgujT7Iy | Realistics, high ground, pink outfit |
| 7 | 14wNqV444DzpgogxswEaqD-unhipUwZtw | Building and editing, pink outfit |

Watch a clip in full before cutting it. Other players' names can be on screen.

## Voice
ElevenLabs connector: `creative_list_voices` to choose, `creative_generate_speech` to record (model `eleven_v4`, `generations_count: 1`), then poll `creative_get_flow_run_status`. Free plan: 10,000 characters a month. Check `account_get_usage` first.
Second way: vidIQ `vidiq_voiceover_generate` (check `vidiq_balance`). Never buy credits or a plan without asking.

## Facts for texts (nothing else, invent nothing)
- Repline: daily Fortnite training. Pick a routine, play set by set with timers and map codes. https://repline.pages.dev
- Runs in the browser (PC, Mac, phone) and as a Windows app with an in-game overlay.
- Quick Start: 15 min, one map, no account needed.
- Pro is free for everyone signed in until 12 February 2027. Sign-in with Discord.
- Personal Plan: write what you want to train, get a routine from it.
- Own Turtle Fights map (box fights): 8160-4899-2924
- Not affiliated with Epic Games. No promise of better placements, no made-up player numbers or quotes.

## Limits
- Texts in the video in English. Goal: new sign-ups.
- TikTok: drafts only, never publish.
- The repo is public: no raw clips, no private data in commits.
