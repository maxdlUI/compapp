// Repline reminders: called every 5 minutes by pg_cron (see 004_gifts_reminders.sql).
// Also sends a DM for every gifted plan (see sendGiftDMs).
// Sends the daily training reminder as a Discord DM from the Repline bot
// and/or as a web push to the browser/iPhone. It only sends what is due and remembers what it sent,
// so calling it more often does no harm.
//
// Secrets (Supabase → Edge Functions → Secrets): DISCORD_BOT_TOKEN, VAPID_PUBLIC, VAPID_PRIVATE.
// SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase.
import { createClient } from "npm:@supabase/supabase-js@2.45.4";
import webpush from "npm:web-push@3.6.7";

const SITE = "https://repline.pages.dev";
const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });

// Our own database calls send a key (023_limits.sql), so nobody else can make the bot run.
async function cronOk(req: Request) {
  const k = req.headers.get("x-cron-key") || "";
  if (!k) return false;
  const { data } = await db.rpc("check_cron_key", { k });
  return data === true;
}
const BOT = Deno.env.get("DISCORD_BOT_TOKEN") || "";
const VPUB = Deno.env.get("VAPID_PUBLIC") || "", VPRIV = Deno.env.get("VAPID_PRIVATE") || "";
let pushReady = false;
try { if (VPUB && VPRIV) { webpush.setVapidDetails("https://repline.pages.dev", VPUB, VPRIV); pushReady = true; } } catch { pushReady = false; }

type Rem = {
  user_id: string; enabled: boolean; at_time: string; days: number[]; tz: string; skip_if_trained: boolean; danger: boolean;
  via_discord: boolean; via_push: boolean; push_sub: unknown; last_sent: string | null; last_danger: string | null;
};

function localNow(tz: string) {
  let zone = tz;
  try { new Intl.DateTimeFormat("en-CA", { timeZone: zone }); } catch { zone = "Europe/Berlin"; }
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", weekday: "short", hourCycle: "h23" })
    .formatToParts(new Date()).map((p) => [p.type, p.value]));
  const dow = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].indexOf(parts.weekday) + 1;
  const date = `${parts.year}-${parts.month}-${parts.day}`;
  const y = new Date(`${date}T12:00:00Z`); y.setUTCDate(y.getUTCDate() - 1);
  return { date, yesterday: y.toISOString().slice(0, 10), dow, mins: Number(parts.hour) * 60 + Number(parts.minute) };
}
const toMins = (t: string) => { const [h, m] = String(t).split(":").map(Number); return h * 60 + (m || 0); };

async function discordDM(discordId: string, content: string, embed?: Record<string, unknown>, components?: unknown[]) {
  if (!BOT || !discordId) return false;
  const h = { Authorization: `Bot ${BOT}`, "Content-Type": "application/json" };
  const ch = await fetch("https://discord.com/api/v10/users/@me/channels", { method: "POST", headers: h, body: JSON.stringify({ recipient_id: discordId }) });
  if (!ch.ok) return false;
  const { id } = await ch.json();
  const msg: Record<string, unknown> = { content, allowed_mentions: { parse: [] } };
  if (embed) msg.embeds = [embed];
  if (components) msg.components = components;
  const r = await fetch(`https://discord.com/api/v10/channels/${id}/messages`, { method: "POST", headers: h, body: JSON.stringify(msg) });
  return r.ok;
}

// Gifted plans: a DM from the Repline bot right after a dev gifts a plan (dev_gift calls this function at once;
// the 5-minute cron catches anything missed). Each gift is claimed first, so it is never sent twice.
const PLAN_NAME: Record<string, string> = { standard: "Standard", pro: "Pro" };
async function sendGiftDMs() {
  const since = new Date(Date.now() - 2 * 86400000).toISOString();
  const { data: gifts } = await db.from("notices").select("id, user_id, payload").eq("kind", "gift").is("dm_at", null).gte("created_at", since).limit(50);
  let sent = 0;
  for (const g of gifts || []) {
    const { data: claimed } = await db.from("notices").update({ dm_at: new Date().toISOString() }).eq("id", g.id).is("dm_at", null).select("id");
    if (!claimed || !claimed.length) continue;
    const { data: prof } = await db.from("profiles").select("discord_id, bonus_until").eq("id", g.user_id).maybeSingle();
    if (!prof?.discord_id) continue;
    const p = (g.payload || {}) as { plan?: string; months?: number; from?: string; note?: string };
    const plan = PLAN_NAME[p.plan || ""] || "a plan", months = Number(p.months || 1);
    const until = prof.bonus_until ? new Date(prof.bonus_until).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "Europe/Berlin" }) : "";
    const lines = [
      `You got **Repline ${plan}** for **${months} ${months === 1 ? "month" : "months"}**${p.from ? `, a gift from **${p.from}**` : ""}. It's already active.`,
      p.note ? `> ${String(p.note).replace(/\n/g, " ")}` : "",
      until ? `Active until **${until}**.` : "",
      `Open Repline and sign in with Discord to use it.`
    ].filter(Boolean);
    const ok = await discordDM(prof.discord_id, "", {
      title: `🎁 You got Repline ${plan}!`, description: lines.join("\n\n"), url: SITE, color: 0xf5f5f7,
      footer: { text: "Repline · repline.pages.dev" }
    });
    if (ok) sent++;
  }
  return sent;
}
async function push(sub: unknown, title: string, body: string) {
  if (!sub || !pushReady) return false;
  try { await webpush.sendNotification(sub as webpush.PushSubscription, JSON.stringify({ title, body, url: SITE })); return true; }
  catch (e) { if ((e as { statusCode?: number }).statusCode === 410) return "gone"; return false; }
}

// The public VAPID key the website uses (index.html). A health check compares it, never prints a secret.
const SITE_VAPID = "BL1_JnQ__0aDN0r83IBLweagLTxyyuCOhgzkmLzJ6Pwn0lGatksVYpFH6308HecpEa-syIeqTYS2pmT-Y6ryTVM";

Deno.serve(async (req) => {
  if (!(await cronOk(req))) return new Response("forbidden", { status: 403 });
  let body: { check?: boolean } = {};
  try { body = await req.json(); } catch { /* cron sends {} */ }
  if (body.check) {
    let vapidValid = false;
    try { webpush.getVapidHeaders("https://fcm.googleapis.com", "https://repline.pages.dev", VPUB, VPRIV, "aes128gcm"); vapidValid = true; } catch { vapidValid = false; }
    return new Response(JSON.stringify({ discordToken: !!BOT, vapidPublic: !!VPUB, vapidPrivate: !!VPRIV, vapidValid, vapidMatchesSite: VPUB === SITE_VAPID }), { headers: { "Content-Type": "application/json" } });
  }
  const gifts = await sendGiftDMs();
  const b2 = body as { gifts?: boolean };
  if (b2.gifts) return new Response(JSON.stringify({ gifts }), { headers: { "Content-Type": "application/json" } });
  const { data: rems, error } = await db.from("reminders").select("*").eq("enabled", true).or("via_discord.eq.true,via_push.eq.true");
  if (error) return new Response(JSON.stringify({ error: error.message }), { status: 500 });
  let sent = 0;
  for (const r of (rems || []) as Rem[]) {
    const now = localNow(r.tz || "Europe/Berlin");
    const at = toMins(r.at_time || "18:00");
    const dueReminder = (r.days || []).includes(now.dow) && now.mins >= at && now.mins < at + 180 && r.last_sent !== now.date;
    if (!dueReminder) continue;

    const [{ data: days }, { data: prof }] = await Promise.all([
      db.from("training_days").select("day, routines, minutes").eq("user_id", r.user_id).eq("day", now.date),
      db.from("profiles").select("discord_id").eq("id", r.user_id).maybeSingle()
    ]);
    const today = (days || [])[0];
    const trained = !!(today && (today.routines > 0 || today.minutes > 0));

    // "Your next session" (044_next_plan.sql): a plan for today waiting → the reminder carries it and links to #next.
    // When the one-time plan DM (edge function `cups`) goes out within 3 hours of now, Discord skips this one (no double DMs).
    const [{ data: np }, { data: near }] = await Promise.all([
      db.from("next_plans").select("for_day, plan, updated_at").eq("user_id", r.user_id).maybeSingle(),
      db.from("cup_reminders").select("starts_at").eq("user_id", r.user_id).eq("window_id", "next:plan")
        .gte("starts_at", new Date(Date.now() - 135 * 60000).toISOString()).lte("starts_at", new Date(Date.now() + 225 * 60000).toISOString())
    ]);
    const plan = np && np.plan && !np.plan.done && np.for_day <= now.date && np.for_day >= now.yesterday && Array.isArray(np.plan.sets) ? np.plan : null;
    const skipDc = !!(near && near.length);
    const safe = (s: unknown, n: number) => String(s ?? "").replace(/[`*_~|<>@#\[\]\\]/g, "").replace(/\s+/g, " ").trim().slice(0, n);

    const send = async (title: string, body: string) => {
      let ok = false;
      if (r.via_discord && prof?.discord_id && !skipDc) {
        if (plan) {
          const sets: any[] = plan.sets.slice(0, 12), total = (plan.sets as any[]).reduce((a, x) => a + (Number(x.min) || 0), 0);
          const lines = sets.map((x, i) => `${i + 1}. ${safe(x.name, 40) || "Set"} · ${Math.max(0, Math.min(300, Math.round(Number(x.min) || 0)))} min`);
          ok = (await discordDM(prof.discord_id, `📋 **Your plan for today is ready** · ${Math.round(total)} min\n${lines.join("\n")}` + (plan.why ? `\n-# ${safe(plan.why, 160)}` : ""), undefined,
            [{ type: 1, components: [{ type: 2, style: 5, label: "Start my plan", url: `${SITE}/#next` }] }])) || ok;
        } else ok = (await discordDM(prof.discord_id, `**${title}**\n${body}\n${SITE}`)) || ok;
      }
      if (r.via_push && r.push_sub) {
        const p = await push(r.push_sub, title, body);
        if (p === "gone") await db.from("reminders").update({ via_push: false, push_sub: null }).eq("user_id", r.user_id);
        ok = p === true || ok;
      }
      if (ok) sent++;
    };

    if (dueReminder) {
      if (!(r.skip_if_trained && trained)) {
        await send("Time for your routine", "Your routines are on Repline.");
      }
      await db.from("reminders").update({ last_sent: now.date }).eq("user_id", r.user_id);
    }
  }
  return new Response(JSON.stringify({ checked: rems?.length || 0, sent, gifts }), { headers: { "Content-Type": "application/json" } });
});
