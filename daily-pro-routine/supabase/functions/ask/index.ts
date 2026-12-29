// Repline question bot for the #ask-a-question channel (a normal text channel).
// The database calls this every minute ({"poll": true}, 015/016_questions_bot.sql). It reads new messages in the channel,
// replies to each question with the player mentioned, and DMs the devs when it has no sure answer.
// It stays out when a dev helps someone or a player replies to a dev, and never repeats a topic to the same player within an hour.
// It asks the `ai` function first (Google Gemini free tier, Repline's facts + Fortnite training tips, 1 Dec 2026); when the AI
// isn't sure or is down, the FAQ below answers; when neither fits, it asks the devs. Nothing costs money.
//
// Secrets: DISCORD_BOT_TOKEN. Deploy with verify_jwt = false (the call carries nothing to trust; it only reads Discord).
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });

// Our own database calls send a key (023_limits.sql), so nobody else can make the bot run.
async function cronOk(req: Request) {
  const k = req.headers.get("x-cron-key") || "";
  if (!k) return false;
  const { data } = await db.rpc("check_cron_key", { k });
  return data === true;
}
const BOT = Deno.env.get("DISCORD_BOT_TOKEN") || "";
const GUILD = "1570385914096783381";
const CHANNEL = "1572188220970635324"; // #ask-a-question
const BUG_CH = "1572181354353926165", IDEA_CH = "1572183657177940049", PARTNER_CH = "1570387452609433690";
const API = "https://discord.com/api/v10";
const H = { Authorization: `Bot ${BOT}`, "Content-Type": "application/json" };
const SITE = "https://repline.pages.dev";

async function api(path: string, method = "GET", body?: unknown) {
  const r = await fetch(API + path, { method, headers: H, body: body ? JSON.stringify(body) : undefined });
  if (r.status === 204) return {};
  const d = await r.json().catch(() => ({}));
  if (!r.ok) console.log("discord", method, path, r.status, JSON.stringify(d).slice(0, 300));
  return r.ok ? d : null;
}
async function devIds(): Promise<string[]> {
  const { data } = await db.from("profiles").select("discord_id").eq("is_dev", true).not("discord_id", "is", null);
  return (data || []).map((r: any) => String(r.discord_id)).filter(Boolean);
}
async function dm(userId: string, payload: Record<string, unknown>): Promise<boolean> {
  const ch = await api("/users/@me/channels", "POST", { recipient_id: userId });
  if (!ch || !ch.id) return false;
  const m = await api(`/channels/${ch.id}/messages`, "POST", payload);
  return !!(m && m.id); // false when Discord refuses (player not in the server or DMs closed)
}
const clip = (s: string, n: number) => { const t = String(s || "").trim(); return t.length > n ? t.slice(0, n - 1) + "…" : t; };
const big = (s: string) => { try { return BigInt(s); } catch { return 0n; } };

// ---------- what the bot knows ----------
// Each entry: words that point to it (with weight) and the answer. The best match wins if it is sure enough.
type Faq = { id: string; keys: [RegExp, number][]; a: string };
const FAQ: Faq[] = [
  { id: "ban", keys: [[/\bban+(ed|nt)?\b|gebannt|sperre|anti.?cheat|\beac\b|easy ?anti|\bsafe\b|sicher|detect(ed)? by|legal|allowed/, 3], [/windows app|app|overlay|tracking|kovaak/, 1]],
    a: "**No, Repline can't get you banned.** It never touches Fortnite: no memory, no game files, no network. The Windows app only looks at the list of running programs (like Task Manager or Discord does), and for KovaaK's it reads the result files KovaaK's saves itself. You can turn both off in **Profile → Training → Tracking**." },
  { id: "download", keys: [[/download|install|herunterlad|installier|setup|\.exe|windows app|desktop app|pc app/, 3], [/where|wo |how|wie|get|bekomm|link/, 1], [/smartscreen|protected your pc|windows warn|virus|defender|unknown publisher|run anyway/, 4]],
    a: `**Get the Windows app here:** ${SITE}/#get (free, Windows 10 and 11, with the three install steps). Run the installer once, after that Repline updates itself. On your phone? Tap **Send it to my PC** there and the bot DMs you the link.\nIf Windows shows **“Windows protected your PC”**, click **More info → Run anyway**. That shows up because the app is new and not signed, it's safe.` },
  { id: "invite", keys: [[/invite (link|reward|bonus)|invit\w* (a )?friends?|einladungslink|freunde? einlad|refer|bring.*friends?/, 3], [/reward|belohn|free|gratis|standard|days|tage/, 1]],
    a: `**Invite a friend, you both get 7 days Standard.** Copy your invite link in **Progress → Friends** (or Profile → Friends & codes). Once your friend signs up with it and finishes their first routine, both of you get 7 days. Every friend counts. Bonus: 3 friends who train on 3 days add 1 month Standard. While Pro is free for everyone (until 12 February 2027) the days start after that.` },
  { id: "mac", keys: [[/\bmac\b|macos|macbook|apple|iphone|ipad|android|phone|handy|mobile|console|playstation|ps5|xbox|switch/, 3]],
    a: `The Windows app is for Windows 10 and 11 only. On **Mac, iPhone, iPad, Android or next to your console** use the website: ${SITE}. It has every routine, timer, map code and leaderboard. Playing on console? Open it on your phone and tap **I play on console**. Tip for iPhone: open it in Safari → Share → **Add to Home Screen**, then you stay signed in.` },
  { id: "signin", keys: [[/sign.?in|log.?in|anmeld|einlogg|account|konto|signed out|logged out|ausgeloggt|abgemeldet/, 3], [/discord|work|geht nicht|doesn.?t|cant|can.?t|problem|error|stay/, 1]],
    a: "You sign in with **Discord**, it's free (top right on the website or in the app → **Sign in**). You stay signed in on that device until you sign out.\nIf you get signed out on **iPhone**: Safari deletes website data after 7 days without a visit. Add Repline to your Home Screen (Share → Add to Home Screen) and that stops.\nStill stuck? Tell us what you see after you click Sign in, a screenshot helps." },
  { id: "plans", keys: [[/price|preis|cost|kost|plan|abo|subscription|premium|\bpro\b|standard|pay|bezahl|kauf|buy|purchase|paypal|card|€|euro|free|kostenlos|gratis/, 2], [/how much|wie viel|when|wann|upgrade|get pro/, 2]],
    a: `**Plans:** Free · **Standard** €3.99 a month (€29.99 a year) · **Pro** €6.99 a month (€49.99 a year). Details: ${SITE}/#plans\n**Right now you don't need to pay anything:** Pro is free for everyone who signs in, until **12 February 2027**. That includes new players. Payments aren't open yet (“Coming soon”).` },
  { id: "count", keys: [[/count|zählt|zaehlt|verified|verifiziert|not counted|didn.?t count|no points|keine punkte|not on the leaderboard|minutes? missing|minuten fehlen/, 3], [/routine|training|set/, 1]],
    a: "**Every minute you really play counts on the leaderboard.** Skip a set or end the routine early and the minutes up to then still count. Our server checks the time while the routine runs, so paused time, the switch countdown or a closed tab add nothing.\n**Verified** (Windows app): Fortnite or KovaaK's running during the game sets gives your routine a mark next to your name.\n**Elo and ranks:** your Elo starts at 1000: +1 per minute, +10 per whole routine, +5 per training day. Ranks: Rookie, Grinder (1300), Contender (2200), Semi-Pro (4000), Pro (8200), Elite (19000). Each new rank gives free plan days." },
  { id: "skip", keys: [[/skip|überspring|ueberspring|free play|competitive play|next set|nächste(n)? set|naechste(n)? set/, 3]],
    a: "**Skip any set** with the skip button or **N**, go back with the back button, and end any time. There is one mode since 1.37: every minute you played still counts on the leaderboard.\nTo get to the next map faster, use the pause between sets (30 seconds by default, change it in **Profile → Training**). Keys: **Space** start/pause · **R** restart · **F** full screen. In the Windows app the same works in game with **Ctrl+Shift+Space / R**." },
  { id: "board", keys: [[/leaderboard|rangliste|rank|platz|points|punkte|playtime|spielzeit|prize|preis(e)?|gewinn|\bwin\b|reward|belohnung|top ?\d+/, 2], [/how|wie|get|bekomm|month|monat|week|woche/, 1]],
    a: `**Ranked by playtime:** every minute you really play counts, also when you skip a set or end early (server-checked, pauses don't count). The **Elo** tab ranks everyone by Elo; This week / This month rank by playtime for the prizes. Weeks start Monday, months on the 1st (Berlin time).\n**Monthly prizes:** #1 3 months Pro · #2–3 1 month Pro · #4–10 1 month Standard. **Weekly Top 3** get a shout-out here.\nYou count from the day you sign up, one account per person. Leaderboard: ${SITE}/#board` },
  { id: "remote", keys: [[/phone remote|remote|fernbedienung|second screen|zweiter bildschirm|(phone|handy).{0,20}(control|steuer|pause|skip|timer)/, 3]],
    a: "The **phone remote** is free for everyone: start a routine on your PC, then tap the **phone icon** on the training page (or *Use your phone as a remote* under Start training) and scan the QR code. Your phone shows the set, time left, the map code and what is next, with **Pause**, **Next set** and **Ready**. Or open repline.pages.dev on your phone with the same Discord account and tap *Phone remote*." },
  { id: "overlay", keys: [[/overlay|in.?game|hotkey|tastenkürzel|shortcut|keybind|taste/, 3]],
    a: "The **in-game overlay** is in the Windows app: it shows your timer on top of Fortnite. Set position (or drag it), size, opacity and sound in **Profile → Overlay & sound**.\n**Hotkeys in game (defaults):** Ctrl+Shift+Space start/pause · Ctrl+Shift+N next · Ctrl+Shift+R restart · Ctrl+Shift+O overlay on/off · Ctrl+Shift+E end routine and open Repline · Ctrl+Shift+B breathing · Ctrl+Shift+H between games · Ctrl+Shift+F10 Game Mode · Ctrl+Shift+C pause the In-game Coach. Since 1.45.0 you can change every key in **Profile → Keybinds** (in-game keys need Ctrl or Alt).\nTip: run Fortnite in **Windowed Fullscreen**, in Fullscreen no overlay can show on top.\nThe overlay is **free** for everyone signed in (Chime sound, Wave and Minimal animation). Standard adds every sound and animation, Pro your own sound. On console: use your phone as a remote (phone icon on the training page)." },
  { id: "trainplan", keys: [[/4.?week|four week|2.?week|two week|7.?day|seven day|several weeks|multi.?week|mehrere wochen|wochenplan|training plan|trainingsplan|over (a|one|1) month|über (4|vier) wochen|progress plan/, 3]],
    a: "**Training plans** (1.47.0): train Quick: Aim, Quick: Mechanics or the Daily Pro Routine over **7 days, 2 weeks or 4 weeks**. Pick the routine, then **Or train it over time** under the lengths. The Personal Plan offers it too after it builds your routine. Choose 3–6 sessions a week and the time per session. Every session takes the same time but gets a little harder (faster freebuild, harder maps, more real fights); the last one repeats session 1 so you can compare. Say Too easy / Too hard after each session and the plan adjusts. It's saved in **My routines** and on **Today**: tap **Continue** any day." },
  { id: "crosshair", keys: [[/crosshair|fadenkreuz|reticle|crosshair ?x|zielkreuz/, 4]],
    a: "**Crosshair** (1.50.0) is free for everyone, also after Free Pro: **Crosshair** in the left menu (https://repline.pages.dev/#crosshair, its own tab since 1.51.0). Pick a preset, change style, colour, length, gap, outline and more, and save up to 8. Preview it on real Fortnite frames (1×/2×/4× zoom). **Share** a crosshair with its code (RPL1-…), or paste a friend's code and **Import**. **Weapon slots:** keys 1–6 each show a crosshair or none (for example none on your pickaxe). **F8** hides or shows all. You can edit it on the website, it shows in the **Windows app** while Fortnite is in front, in **Windowed Fullscreen**. Repline never touches the game. Check your tournament's rules before you use it there." },
  { id: "gamemode", keys: [[/game ?mode|gaming.?modus|tab(bing)? ?out|alt.?tab|windows.?(key|taste)|raustabb?|rausgetabb?t|minimi[sz]/, 4]],
    a: "**Game Mode** (1.50.0, Windows app, free) stops accidental tab-outs while Fortnite is in front: **Windows key** (tap it twice quickly if you need it), **Alt+Tab**, **Alt+Esc** and **Ctrl+Esc**. Ctrl+Alt+Del always works. Switch it on in **In-game Tools → Game Mode** (left menu), and on or off in game with **Ctrl+Shift+F10** (change it in Profile → Keybinds). If it says *Not available*, your antivirus may have stopped repline-guard.exe: allow it or reinstall Repline." },
  { id: "igcoach", keys: [[/in.?game ?coach|focus ?cue|look ?around|drink water|wasser|callouts?|calls? in game|coach in (my|your) ear/, 4]],
    a: "**In-game Coach** (1.53.0, replaced Focus Cue): open **In-game Tools** in the left menu and switch on **In-game Coach**. It runs with your routine (or press Start session for free play) and calls out what you picked: **Game** (head height, look around, zone, mats, reset), **Body** (water, slow breath, loose hands, eyes far away, warm hands) and **Mind** (your if-then plan, one calm word, next fight). Each call: off, Rare, Normal or Often. Presets: Match, Drill, Long session, Calm head, Cup. Water, eyes and warm hands only come in breaks between sets; in the Cup warm-up it stays almost quiet. Up to 3 own calls. Pause 10 min with the button or **Ctrl+Shift+C** in game (Windows app, change it in Profile → Keybinds)." },
  { id: "noopen", keys: [[/(app|repline).{0,30}(doesn.?t|does not|won.?t|will not|not) (open|start|show)|(öffnet|startet) (sich )?nicht|kein fenster|no window|task ?manager/, 5]],
    a: "**Windows app does not open?** Versions 1.48.0 and 1.48.1 could get stuck: Repline shows in Task Manager but no window appears. Fix: download Repline again from https://repline.pages.dev/download/windows and install it over the old one (no need to uninstall). Your routines, stats and settings are in your account and stay. Version 1.48.2 fixes the cause." },
  { id: "design148", keys: [[/where is (the )?(music|more)|more (page|tab) (gone|missing)|music (tab|gone|missing)|mind ?(&|and) ?body|musik (weg|fehlt)|title bar|titelleiste|full ?screen|vollbild|f11/, 3]],
    a: "**Repline 1.51:** the More page is gone, everything is in the left menu: Training (Today, Routines, Personal Plan, Mentality, Hand warm-up, Progress), In game (Crosshair, In-game Tools, Music), Squad (Teams, Friends), News, Tweaks, plus the Discord card and Plans at the bottom. The Windows app uses the normal Windows title bar again, in dark (since 1.48.2). **F11** switches full screen. Since **1.56** there is one look: black to grey, glowing yellow for the main action and what is active. The Appearance choice is gone." },
  { id: "tweaks", keys: [[/\btweaks?\b|less (ram|cpu|resources)|weniger (ram|leistung)|(uses?|using|braucht) (too much|zu viel) (ram|cpu|memory|speicher)|switch (off|features)|turn off features|ausschalten/, 3]],
    a: "**Tweaks** (1.51.0, left menu, https://repline.pages.dev/#tweaks): switch off what you don't use and it stops running: overlay, crosshair, Game Mode, In-game Tools, hotkeys, game check, Discord status, music, Mentality, Personal Plan, Squad, the animated background (lite look) and starting with Windows. Presets: Everything, Training only, Crosshair only, Minimum. Switched-off tabs leave the menu; turn them back on there any time. **Show the tour again** is there too." },
  { id: "founding", keys: [[/founding|founder|gold(en)? name|goldene?r? name|name (is |in )?gold|early supporter/, 3]],
    a: "**Founding Player** (1.46.0): every account created before **13 February 2027, 00:00 Berlin** (the end of Free Pro) gets a **gold name** with a light running through it, for good. It shows on every leaderboard (Elo, This week, This month, Friends), on your player card and in Teams. Hover or tap the name: *Founding Player · joined <month>*. No plan or routine needed, and it stays after Free Pro ends. With Animations off the gold stays still." },
  { id: "music", keys: [[/music|musik|\bsongs?\b|\blied(er)?\b|mp3|spotify|music player|own playlist|eigene playlist/, 3]],
    a: "**Music** (1.45.0, free): open **Music** in the left menu (under In game) and pick a folder on your PC. Repline plays the **MP3** files in it and its subfolders, with title, artist and length from the tags. **All** is your whole folder; make your own playlists with **+ New playlist**, then add songs with **+**. Nothing is uploaded.\nThe player bar stays at the bottom on every page. Music gets quieter while the In-game Coach speaks or a set alert plays (Profile → Overlay & sound → Music).\nWindows app: the song can show in the overlay (Always, Only in breaks, Off), and Ctrl+Shift+M play/pause, Ctrl+Shift+. next, Ctrl+Shift+, previous, Ctrl+Shift+Up/Down volume (change them in Profile → Keybinds). Website: Chrome or Edge on a computer." },
  { id: "kovaaks", keys: [[/kovaak|kovak|aim ?trainer|aim score|aim progress|playlist/, 3]],
    a: "**KovaaK's tracking** (Windows app): Repline reads the result files KovaaK's saves itself and shows your progress on the **Aim** page. Turn it on in **Profile → Training → Tracking**. If nothing shows up, play one scenario after turning it on, and if KovaaK's is on another drive, pick the folder there (**Choose folder**).\nThe playlist share codes are in each KovaaK's set: copy, then KovaaK's → Playlists → Import." },
  { id: "detect", keys: [[/game detect|not detected|nicht erkannt|erkennt|doesn.?t see|fortnite (isn.?t|not) (running|open)|no verified|nicht verifiziert/, 4]],
    a: "**Game detection** checks the list of running programs for Fortnite or KovaaK's during the game sets. Make sure **Profile → Training → Tracking → Game detection** is on and the game is really running (not only the launcher) during at least most of the game sets. It only works in the Windows app, the website can't see your games." },
  { id: "coach", keys: [[/personal plan|coach|ai routine|ki routine|\bai\b|\bki\b|made for (me|you)|custom routine for me/, 3]],
    a: `**Personal Plan** (${SITE}/#ai): pick how much time you have (15 min to 90 min) and write what you want to train, like “my edits are bad, cup in 3 days”, and you get a routine made for you. Free: 1 a week, Standard: 1 a day, Pro: 3 a day (until 12 February 2027 everyone signed in has Pro for free).\nThe more you say (weak spots, cup date, input), the better it fits.\n**After every routine** Repline also builds your next one from two quick answers (free, does not count against the limit). Pick a time and this bot DMs you the plan.` },
  { id: "short", keys: [[/short|quick|kurz|schnell|15 ?min|little time|wenig zeit|no time|keine zeit|too long|zu lang|first routine|erste routine|where (do i|to) start|wo anfangen|start here/, 3]],
    a: `**Quick Start** is 15 minutes on one map: edits, building, piece control. Perfect for your first routine or a busy day: ${SITE}/#quick\nAnd if a longer routine runs late: just end it. Every minute you played still counts on the leaderboard.` },
  { id: "own", keys: [[/own routine|eigene routine|create (a )?routine|make (a )?routine|builder|erstell|import code|share code|teilen|share (my|a) routine/, 3]],
    a: "**Your own routines:** Home → **My routines → New**, pick sets and times. Free: 1 own routine, Standard: 2, Pro: unlimited.\nTo **share** one, open it and copy its code. To use a friend's, click **Import code** and paste it." },
  { id: "creator", keys: [[/creator code|support.?a.?creator|code von|creator/, 3]],
    a: "**Creator codes:** enter a creator's code in **Profile → Friends & codes** to support them. Want your own code as a creator? Post in <#" + PARTNER_CH + ">." },
  { id: "partner", keys: [[/partner|sponsor|collab|zusammenarbeit|map creator|my map|meine map|esports team|clan/, 2]],
    a: "Map creator, esports team, creator or coach? Tell us who you are in <#" + PARTNER_CH + "> and we'll get back to you." },
  { id: "remind", keys: [[/remind|erinner|notification|benachrichtig|push/, 3]],
    a: "**Reminders:** Profile → Training → **Reminder**. Pick a time and days, then how you want it: Discord DM (stay in this server so the bot can message you), browser push or the Windows app. You can skip it on days you already trained.\nAfter a routine you can also pick a time for **your next plan**: the bot DMs it with a Start button.\nNot in the server yet? On the Repline home page click **Join the Repline Discord**: you're added in one click." },
  { id: "cups", keys: [[/\bcups?\b|tournament|turnier|ranked cup|cash cup|fncs|when is the next|wann ist der n/, 3]],
    a: "**Cups:** the Today page on " + SITE + " shows every Fortnite cup in your region, live from Epic, with a countdown and the next 7 days. On a cup day your warm-up gets times (hands 45 min before, then the Cup warm-up). Tap **Remind me 45 min before** and this bot DMs you. Change your region with the **EU ▾** button." },
  { id: "turtlemap", keys: [[/turtle|pocket ?fights|forever|für immer|(own|new|your|repline'?s?) map|(eigene|neue|deine) map|8160/, 5]],
    a: "**Pocket Fights** is our own map: code **8160-4899-2924**. Free for all, pick your weapons, builds reset every 45 seconds. In Fortnite: Discover → search the code → play. It's used in every Turtle Fights set.\n**When the map reaches 10 average players over 7 days, Repline stays free for everyone, forever.** It isn't there yet." },
  { id: "ignite", keys: [[/ignite|\bigt\b/, 6]],
    a: "**IGNITE** is a separate program for players who place in Fortnite cups. **Nothing is paid out yet.** Rules and status are on its own Discord: https://discord.gg/E8VNx3xKAH\nAge 13+, under 18 with a parent's OK. This promotion is not sponsored, endorsed, or administered by Epic Games, Inc." },
  { id: "mapcode", keys: [[/map ?code|island code|code for|wo finde ich die map|which map|welche map/, 3]],
    a: "Every set shows its **map code** with a copy button. In Fortnite: Discover → search the code → play. The maps we use are listed in each routine before you start." },
  { id: "update", keys: [[/update|version|aktualis|new version|neue version|outdated|veraltet/, 2]],
    a: "The Windows app **updates itself**: when a new version is out it downloads in the background and asks you to restart. If it got stuck, reinstall from " + SITE + "/download/windows, your data stays (it's in your account)." },
  { id: "bug", keys: [[/bug|error|fehler|crash|absturz|stürzt|broken|kaputt|doesn.?t work|not working|funktioniert nicht|geht nicht|freez(es|ing)|black screen|schwarz/, 3]],
    a: `Sounds like a bug. Please report it in <#${BUG_CH}> (button or \`/bug\`) or in Repline → **Profile → Help → Report a bug**: version and device are added for you and the devs get it right away. You'll get a message when it's fixed.` },
  { id: "idea", keys: [[/idea|idee|suggest|vorschlag|feature|wish|wunsch|would be (cool|nice)|wäre cool|waere cool|please add|can you add|could you add|könnt ihr|koennt ihr|bitte (ein)?bauen|hinzufügen/, 3]],
    a: `Love it! Post ideas in <#${IDEA_CH}> (button or \`/idea\`) or in Repline → **Profile → Help → Suggest a feature**. Everyone can upvote, the devs see every idea.` },
  { id: "keys", keys: [[/keyboard|keys|tasten|controls|steuerung/, 2]],
    a: "Keys on the website and in the app: **Space** start/pause · **R** restart (+15 s while you switch) · **N** next when the set is done · **F** full screen. In game (Windows app): **Ctrl+Shift+Space / N / R / O / E**, **Ctrl+Shift+B** breathing, **Ctrl+Shift+H** between games, **Ctrl+Shift+F10** Game Mode, **Ctrl+Shift+C** pause the In-game Coach. These are the defaults: change any key in **Profile → Keybinds**." },
  { id: "pause", keys: [[/pause|break|countdown|timer (between|zwischen)|zwischen den sets/, 2]],
    a: "Between sets there's a short break to open the next map: **30 seconds** by default, then the set starts on its own. Change it in **Profile → Training**." },
  { id: "teams", keys: [[/\bteams?\b|duo|trio|coach(es|ing)?\b|invite code|einladungscode/, 2], [/create|join|beitreten|erstellen|how|wie/, 1]],
    a: "**Teams** (own tab in the menu): make a Duo or Trio with up to 2 coaches, free. **Create a team** and share the invite code, or **Join** with a code. Coaches see every player's training stats, assign routines (they show up on Today), write private notes, set a focus of the week (goes into every Personal Plan) and pick a team cup (everyone gets the reminder 45 min before). After the cup players send placement and what went wrong. https://repline.pages.dev/#teams" },
  { id: "cuphead", keys: [[/cup head|mental warm|between games|calm hands|cold hands|kalte h(ä|ae)nde|shaky hands|zittern|nervous|nerv(ö|oe)s|nerves|adrenalin|tilt(ed)?\b|ctrl\+shift\+h/, 3]],
    a: "**Cup head** (Mentality, free): **Mental warm-up** (5 min: long breaths out, call it excitement, play your first minute in your head, pick an if-then plan and one word, warm hands), **Calm hands** (2 min, for cold or shaky hands) and **Between games** (60 s after every death or game). On a cup day Today shows the Mental warm-up 5 min before the cup, and a Between games button while the cup runs. Windows app: **Ctrl+Shift+H** shows Between games in the overlay. https://repline.pages.dev/#mind" },
  { id: "map", keys: [[/\bmap tab\b|island map|draw on the map|auf die (karte|map) (malen|zeichnen)|ruler|lineal|sight range|sichtweite/, 3]],
    a: "The **Map** tab is gone (removed on 8 Dec 2026). Repline is a training tool: routines, warm-ups and focus, not match analysis." },
  { id: "what", keys: [[/what is repline|was ist repline|how does (it|repline) work|wie funktioniert|what does repline/, 4]],
    a: `**Repline** is daily Fortnite training like the pros do it: pick a routine, then train set by set with timers, map codes and KovaaK's playlists. A leaderboard by playtime with prizes, and a Personal Plan made for you. New here? Start with the 15-min Quick Start: ${SITE}/#quick` },
];

const norm = (t: string) => " " + String(t || "").toLowerCase().replace(/<@!?\d+>/g, " ").replace(/\s+/g, " ") + " ";
function match(text: string, skip: string[] = []) {
  const t = norm(text);
  const scored = FAQ.filter((f) => !skip.includes(f.id)).map((f) => ({ f, s: f.keys.reduce((n, [re, w]) => n + (re.test(t) ? w : 0), 0) }))
    .filter((x) => x.s >= 3).sort((a, b) => b.s - a.s);
  if (!scored.length) return [];
  // a second answer only if it is just as sure as the first (questions often ask two things)
  return scored.filter((x, i) => i === 0 || (i === 1 && x.s >= scored[0].s)).map((x) => x.f);
}
const THANKS = /^\s*(thx|thanks|thank you|ty|danke|dankeschön|merci|ok(ay)?|perfect|perfekt|works|klappt|geht jetzt|solved|gelöst|nice|top|👍|🙏|❤️)[\s!.,]*\S{0,20}$/i;

// ---------- the poll ----------
const QUESTION = /\?|^\s*(how|what|why|when|where|which|who|can|could|is|are|do|does|did|will|wie|was|warum|wieso|wann|wo|welche[rsn]?|kann|könnt|gibt|ist|sind|hat|habe|muss)\b|\bhelp\b|hilfe|problem/i;
const jump = (id: string) => `https://discord.com/channels/${GUILD}/${CHANNEL}/${id}`;
let CRON_KEY = ""; // our own key from this run's request, passed on to the `ai` function
async function aiAnswer(q: string): Promise<string> {
  try {
    const ctl = new AbortController(); const tm = setTimeout(() => ctl.abort(), 20000);
    const r = await fetch(Deno.env.get("SUPABASE_URL") + "/functions/v1/ai", { method: "POST", signal: ctl.signal,
      headers: { "Content-Type": "application/json", "x-cron-key": CRON_KEY }, body: JSON.stringify({ mode: "ask", q }) });
    clearTimeout(tm);
    const j: any = await r.json().catch(() => null);
    return j && j.sure && typeof j.answer === "string" ? j.answer : "";
  } catch { return ""; }
}

async function reply(m: any, content: string) {
  await api(`/channels/${CHANNEL}/messages`, "POST", {
    content: clip(content, 1990),
    allowed_mentions: { users: [m.author.id] },
    message_reference: { message_id: m.id, fail_if_not_exists: false },
  });
}
async function recent(user: string, minutes: number) {
  const { data } = await db.from("ask_answers").select("faq").eq("user_id", user).gt("at", new Date(Date.now() - minutes * 60000).toISOString());
  return (data || []).map((r: any) => String(r.faq));
}

async function poll() {
  let { data: cur } = await db.from("ask_threads").select("*").eq("thread_id", CHANNEL).maybeSingle();
  if (!cur) {
    await db.from("ask_threads").upsert({ thread_id: CHANNEL, title: "#ask-a-question", last_seen: CHANNEL }, { onConflict: "thread_id", ignoreDuplicates: true });
    ({ data: cur } = await db.from("ask_threads").select("*").eq("thread_id", CHANNEL).maybeSingle());
  }
  if (!cur) return { error: "no cursor" };
  const msgs = ((await api(`/channels/${CHANNEL}/messages?after=${cur.last_seen}&limit=50`)) || [])
    .sort((a: any, b: any) => (big(a.id) < big(b.id) ? -1 : 1));
  if (!msgs.length) return { messages: 0 };
  // claim these messages (conditional update: only one run wins)
  const { data: claimed } = await db.from("ask_threads").update({ last_seen: msgs[msgs.length - 1].id, updated_at: new Date().toISOString() })
    .eq("thread_id", CHANNEL).eq("last_seen", cur.last_seen).select();
  if (!claimed || !claimed.length) return { skipped: true };
  const devs = new Set(await devIds());
  let answered = 0;
  for (const m of msgs) {
    if (!m.author || m.author.bot || ![0, 19].includes(m.type)) continue;
    const uid = String(m.author.id);
    const ref = m.referenced_message;
    // a dev helping someone (reply to or mention of another player): stay out of it; a dev's own question gets an answer
    if (devs.has(uid) && ((ref && ref.author && !ref.author.bot && String(ref.author.id) !== uid) || (m.mentions || []).some((u: any) => !u.bot && String(u.id) !== uid))) continue;
    if (ref && ref.author && String(ref.author.id) !== uid && devs.has(String(ref.author.id))) continue; // talking with a dev
    const text = String(m.content || "");
    const given = await recent(uid, 60);
    if (THANKS.test(text)) {
      if (given.length) await api(`/channels/${CHANNEL}/messages/${m.id}/reactions/${encodeURIComponent("✅")}/@me`, "PUT");
      continue;
    }
    // 1) the AI first: it understands the whole question (max 5 AI answers per player an hour); 2) the FAQ when the AI
    // can't answer or is down; 3) the devs. (Before 1 Dec the FAQ came first and matched single words like "ingame".)
    const looksAsk = text.trim().length >= 12 || (QUESTION.test(text) && text.trim().length >= 8);
    const aiA = looksAsk && given.filter((g) => g === "ai").length < 5 ? await aiAnswer(text) : "";
    const faqs = aiA ? [] : match(text, given);
    if (aiA) {
      const first = !given.length;
      await reply(m, `${first ? "Hey " : ""}<@${uid}>${first ? "! 👋" : ""} ` + aiA + "\n-# AI answer · if something's wrong, the team will correct it");
      await db.from("ask_answers").insert({ user_id: uid, faq: "ai" });
      for (const d of devs) await dm(d, { content: `🤖 **AI answered in #ask-a-question** (please check)\n> ${clip(text, 400).replace(/\n/g, "\n> ")}\n${clip(aiA, 900)}\n${jump(m.id)}`, allowed_mentions: { parse: [] } });
      answered++;
    } else if (faqs.length) {
      const first = !given.length;
      await reply(m, `${first ? "Hey " : ""}<@${uid}>${first ? "! 👋" : ""} ` + faqs.map((f) => f.a).join("\n\n") +
        (first ? "\n-# I'm the Repline bot. Not what you meant? Ask again in other words, or the team will help." : ""));
      await db.from("ask_answers").insert(faqs.map((f) => ({ user_id: uid, faq: f.id })));
      answered++;
    } else if (QUESTION.test(text) && text.trim().length >= 8 && !given.includes("devs")) {
      await reply(m, `<@${uid}> Good question! I don't have a sure answer, so I've asked the team. Someone will reply here soon. ⏳`);
      for (const d of devs) {
        await dm(d, { content: `❓ **Question in #ask-a-question the bot couldn't answer**\nFrom **${clip(m.author.global_name || m.author.username, 40)}**\n> ${clip(text, 600).replace(/\n/g, "\n> ")}\n${jump(m.id)}`, allowed_mentions: { parse: [] } });
      }
      await db.from("ask_answers").insert({ user_id: uid, faq: "devs" });
      answered++;
    }
  }
  return { messages: msgs.length, answered };
}

// ---------- welcome DMs for new players (017_welcome.sql, 018_short_starts.sql) ----------
const linkBtn = (label: string, url: string) => ({ type: 2, style: 5, label, url });
async function welcomeDms() {
  const now = Date.now(), iso = (ms: number) => new Date(ms).toISOString();
  let sent = 0;
  const { data: fresh } = await db.from("profiles").select("id, discord_id, username").is("welcome_dm_at", null)
    .not("discord_id", "is", null).gt("created_at", iso(now - 2 * 864e5)).limit(10);
  for (const p of fresh || []) {
    await db.from("profiles").update({ welcome_dm_at: iso(now) }).eq("id", p.id).is("welcome_dm_at", null);
    await dm(String(p.discord_id), {
      embeds: [{ color: 0xffc23a, title: `Welcome to Repline${p.username ? ", " + clip(p.username, 40) : ""}!`,
        description: "Start with **Quick Start**: 15 minutes, one map, three sets. Or let us build a routine just for you with your **Personal Plan**." }],
      components: [{ type: 1, components: [linkBtn("Quick Start · 15 min", `${SITE}/#quick`), linkBtn("Build my Personal Plan", `${SITE}/#ai`)] }],
    });
    sent++;
  }
  const { data: waiting } = await db.from("profiles").select("id, discord_id").not("welcome_dm_at", "is", null).is("nudge_dm_at", null)
    .not("discord_id", "is", null).lt("created_at", iso(now - 864e5)).gt("created_at", iso(now - 4 * 864e5)).limit(10);
  for (const p of waiting || []) {
    const { count: runs } = await db.from("routine_runs").select("id", { count: "exact", head: true }).eq("user_id", p.id).not("finished_at", "is", null);
    const { count: days } = await db.from("training_days").select("day", { count: "exact", head: true }).eq("user_id", p.id).gt("routines", 0);
    await db.from("profiles").update({ nudge_dm_at: iso(now) }).eq("id", p.id).is("nudge_dm_at", null);
    if ((runs || 0) + (days || 0) > 0) continue;
    await dm(String(p.discord_id), {
      content: "Your first routine: Quick Start, 15 minutes on one map, no setup.",
      components: [{ type: 1, components: [linkBtn("Quick Start · 15 min", `${SITE}/#quick`), linkBtn("Open Repline", SITE)] }],
    });
    sent++;
  }
  // day 3: one more reminder for players who haven't trained in the last 2 days (018_short_starts.sql)
  const { data: day3 } = await db.from("profiles").select("id, discord_id").not("nudge_dm_at", "is", null).is("nudge2_dm_at", null)
    .not("discord_id", "is", null).lt("created_at", iso(now - 2.5 * 864e5)).gt("created_at", iso(now - 7 * 864e5)).limit(10);
  const since = new Date(now - 2 * 864e5).toISOString().slice(0, 10);
  for (const p of day3 || []) {
    await db.from("profiles").update({ nudge2_dm_at: iso(now) }).eq("id", p.id).is("nudge2_dm_at", null);
    const { count: recent } = await db.from("routine_runs").select("id", { count: "exact", head: true }).eq("user_id", p.id).not("finished_at", "is", null).gte("day", since);
    if ((recent || 0) > 0) continue;
    const { count: ever } = await db.from("routine_runs").select("id", { count: "exact", head: true }).eq("user_id", p.id).not("finished_at", "is", null);
    await dm(String(p.discord_id), {
      content: (ever || 0) > 0
        ? "Quick Start takes 15 minutes on one map. After it, Repline builds your next session from two answers."
        : "Quick Start: 15 minutes on one map (edits, building, piece control).",
      components: [{ type: 1, components: [linkBtn("Quick Start · 15 min", `${SITE}/#quick`), linkBtn("Open Repline", SITE)] }],
    });
    sent++;
  }
  sent += await comebackDms(now);
  return sent;
}

// ---------- comeback reminders (019_discord_join.sql) ----------
// Players in the Discord who haven't trained for 3+ days get a short reminder in the evening (Berlin),
// at most every 4 days and 3 times in a row. Training again resets the count.
const COMEBACK = [
  "Quick Start: 15 minutes on one map (edits, building, piece control).",
  "15-minute warm-up before you queue: Quick Start, one map.",
  "After your next routine, Repline builds the one after from two answers and can send it to you here.",
];
async function comebackDms(now: number) {
  const h = Number(new Intl.DateTimeFormat("en-GB", { hour: "numeric", hour12: false, timeZone: "Europe/Berlin" }).format(now));
  if (h < 17 || h > 20) return 0;
  const iso = (ms: number) => new Date(ms).toISOString();
  const { data: list } = await db.from("profiles").select("id, discord_id, created_at, comeback_dm_at, comeback_count")
    .not("discord_joined_at", "is", null).not("discord_id", "is", null).lt("created_at", iso(now - 3 * 864e5))
    .or(`comeback_dm_at.is.null,comeback_dm_at.lt.${iso(now - 4 * 864e5)}`).limit(20);
  let sent = 0;
  for (const p of list || []) {
    const { data: last } = await db.from("routine_runs").select("day").eq("user_id", p.id).not("finished_at", "is", null).order("day", { ascending: false }).limit(1).maybeSingle();
    const lastMs = last ? Date.parse(last.day + "T12:00:00Z") : 0;
    let count = p.comeback_count || 0;
    if (lastMs && p.comeback_dm_at && lastMs > Date.parse(p.comeback_dm_at)) count = 0; // trained since the last reminder
    if (lastMs > now - 3 * 864e5) { if (count !== (p.comeback_count || 0)) await db.from("profiles").update({ comeback_count: count }).eq("id", p.id); continue; }
    if (count >= 3) continue;
    await db.from("profiles").update({ comeback_dm_at: iso(now), comeback_count: count + 1 }).eq("id", p.id);
    const text = !lastMs ? "You have no routine yet. Quick Start: 15 minutes on one map, no setup." : COMEBACK[count % COMEBACK.length];
    const ok = await dm(String(p.discord_id), { content: text, components: [{ type: 1, components: [linkBtn("Quick Start · 15 min", `${SITE}/#quick`), linkBtn("Open Repline", SITE)] }] });
    if (ok) sent++;
    else console.log("comeback dm failed", p.id);
  }
  return sent;
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return new Response("ok");
  if (!(await cronOk(req))) return new Response("forbidden", { status: 403 });
  CRON_KEY = req.headers.get("x-cron-key") || "";
  let b: any = {}; try { b = await req.json(); } catch { /* ignore */ }
  if (b && b.test) return new Response(JSON.stringify(match(String(b.test)).map((f) => f.id)), { headers: { "Content-Type": "application/json" } });
  if (!b || !b.poll) return new Response("{}", { status: 400 });
  try {
    const out: any = await poll();
    try { out.welcome = await welcomeDms(); } catch (e) { console.log("welcome", e); }
    return new Response(JSON.stringify(out), { headers: { "Content-Type": "application/json" } });
  }
  catch (e) { console.log("poll", e); return new Response(JSON.stringify({ error: String(e) }), { status: 500 }); }
});
