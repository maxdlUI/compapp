// Cup calendar sync (029_cups.sql). The database calls this every 2 hours with x-cron-key.
// Reads upcoming Fortnite cups from Cito API (free plan: 500 calls a month, so never call it more often),
// writes every time window of the last 35 and next 21 days into public.cups (the past ones let the app show weekly
// cups as "expected" before Epic lists them, Epic only lists a few days ahead) and removes older windows.
// {"remind": true} (030_cup_reminders.sql, every 5 minutes when one is due): sends the "45 min before" Discord DMs,
// the PC reminders after a phone sign-in ("pc:first", "pc:again"), "Send it to my PC" ("pc:app", 045_get_app.sql) and the "Your next session" plan ("next:plan", 044_next_plan.sql).
// Secrets: CITO_API_KEY, DISCORD_BOT_TOKEN. Deploy with verify_jwt = false (the cron key is checked here).
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const KEY = Deno.env.get("CITO_API_KEY") || "";
const IMG = /^https:\/\/cdn2\.unrealengine\.com\/[A-Za-z0-9._/%-]+$/;
const clip = (s: unknown, n: number) => String(s ?? "").slice(0, n);

async function cronOk(req: Request) {
  const k = req.headers.get("x-cron-key") || "";
  if (!k) return false;
  const { data } = await db.rpc("check_cron_key", { k });
  return data === true;
}

const BOT = Deno.env.get("DISCORD_BOT_TOKEN") || "";
async function dc(path: string, body: unknown) {
  const r = await fetch("https://discord.com/api/v10" + path, { method: "POST", headers: { Authorization: `Bot ${BOT}`, "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return r.ok ? await r.json().catch(() => ({})) : null;
}
async function remind() {
  const now = Date.now();
  const { data } = await db.from("cup_reminders").select("user_id, window_id, name, starts_at").is("sent_at", null)
    .lte("starts_at", new Date(now + 46 * 60000).toISOString()).limit(200);
  let sent = 0;
  for (const r of data || []) {
    const t = Date.parse(r.starts_at);
    await db.from("cup_reminders").update({ sent_at: new Date().toISOString() }).eq("user_id", r.user_id).eq("window_id", r.window_id);
    if (t < now) continue; // too late, never send an old reminder
    const { data: p } = await db.from("profiles").select("discord_id").eq("id", r.user_id).maybeSingle();
    if (!p?.discord_id || !BOT) continue;
    const ch = await dc("/users/@me/channels", { recipient_id: p.discord_id });
    if (!ch?.id) continue;
    const u = Math.floor(t / 1000);
    let content = `⏰ **${clip(r.name, 100)}** starts <t:${u}:t> (<t:${u}:R>).\nWarm up now: 3 min hands, then the Cup warm-up.\n<https://repline.pages.dev/>`;
    let comps: unknown[] | undefined;
    const GET = { type: 2, style: 5, label: "Get the Windows app", url: "https://repline.pages.dev/#get" };
    if (r.window_id === "pc:app") {
      // "Send it to my PC" from a phone (045_get_app.sql): the download page link, sent right away
      content = `💻 **Repline for Windows** · free\nOpen this on your **PC**: the download starts there, then three short steps.\n<https://repline.pages.dev/#get>`;
      comps = [{ type: 1, components: [GET] }];
    } else if (String(r.window_id).startsWith("pc:")) {
      // the reminders after a phone sign-in (join function, tonight and the next evening): skipped once the player trained
      const { count } = await db.from("routine_runs").select("id", { count: "exact", head: true }).eq("user_id", r.user_id);
      if (count) continue;
      content = r.window_id === "pc:again"
        ? `🎮 Still on for your first routine? On your **PC**: Quick Start is 15 minutes on one map. With the Windows app the timer sits over your game.`
        : `🎮 Time for your first Repline routine. Open this on your **PC**: Quick Start takes 15 minutes, one map, no setup.`;
      comps = [{ type: 1, components: [{ type: 2, style: 5, label: "Quick Start · 15 min", url: "https://repline.pages.dev/#quick" }, GET] }];
    }
    if (r.window_id === "next:plan") {
      // "Your next session" (044_next_plan.sql): the plan the player built after their last routine, at the time they picked.
      // Skipped when they already started a routine since they made it, or the plan is done.
      const { data: np } = await db.from("next_plans").select("plan, updated_at").eq("user_id", r.user_id).maybeSingle();
      if (!np || !np.plan || np.plan.done) continue;
      const { count } = await db.from("routine_runs").select("id", { count: "exact", head: true }).eq("user_id", r.user_id).gt("started_at", np.updated_at);
      if (count) continue;
      const safe = (s: unknown, n: number) => clip(String(s ?? "").replace(/[`*_~|<>@#\[\]\\]/g, "").replace(/\s+/g, " ").trim(), n);
      const sets: any[] = Array.isArray(np.plan.sets) ? np.plan.sets.slice(0, 12) : [];
      const total = (np.plan.sets as any[]).reduce((a, x) => a + (Number(x.min) || 0), 0);
      const lines = sets.map((x, i) => `${i + 1}. ${safe(x.name, 40) || "Set"} · ${Math.max(0, Math.min(300, Math.round(Number(x.min) || 0)))} min`);
      content = `📋 **Your plan for today is ready** · ${Math.round(total)} min\n${lines.join("\n")}` + (np.plan.why ? `\n-# ${safe(np.plan.why, 160)}` : "");
      comps = [{ type: 1, components: [{ type: 2, style: 5, label: "Start my plan", url: "https://repline.pages.dev/#next" }] }];
    }
    const m = await dc(`/channels/${ch.id}/messages`, comps ? { content, components: comps, allowed_mentions: { parse: [] } } : { content });
    if (m?.id) sent++;
  }
  return sent;
}

Deno.serve(async (req) => {
  if (!(await cronOk(req))) return new Response("forbidden", { status: 403 });
  const body: any = await req.json().catch(() => ({}));
  if (body && body.remind) return new Response(JSON.stringify({ ok: true, sent: await remind() }), { headers: { "content-type": "application/json" } });
  if (!KEY) return new Response("no key", { status: 500 });
  const r = await fetch("https://api.citoapi.com/api/v1/fortnite/matches/upcoming", { headers: { authorization: "Bearer " + KEY } });
  if (!r.ok) return new Response(JSON.stringify({ ok: false, status: r.status }), { status: 502 });
  const j: any = await r.json().catch(() => ({}));
  const list: any[] = Array.isArray(j?.data?.epic) ? j.data.epic : [];
  const now = Date.now(), until = now + 21 * 864e5, rows = new Map<string, any>();
  for (const e of list) {
    const regions: string[] = (Array.isArray(e.regions) ? e.regions : []).filter((g: unknown) => typeof g === "string" && /^[A-Z]{2,5}$/.test(g));
    const wins: any[] = Array.isArray(e.windows) && e.windows.length ? e.windows : [{ windowId: e.eventWindowId, startTime: e.startTime, endTime: e.endTime, round: e.round }];
    const img = [e.squareImage, e.imageUrl, e.tileImage].find((u) => typeof u === "string" && IMG.test(u)) || null;
    for (const w of wins) {
      const s = Date.parse(w.startTime), en = Date.parse(w.endTime);
      if (!w.windowId || !isFinite(s) || !isFinite(en) || en < now - 35 * 864e5 || s > until) continue;
      for (const g of regions.slice(0, 1)) {
        rows.set(clip(w.windowId, 120), {
          window_id: clip(w.windowId, 120), event_id: clip(e.eventId || e.tournamentId, 120), name: clip(e.name, 120),
          round_name: w.round ? "Round " + Number(w.round) : clip(e.windowName, 60) || null, region: g,
          starts_at: new Date(s).toISOString(), ends_at: new Date(en).toISOString(), image: img, source: "cito", updated_at: new Date().toISOString()
        });
      }
    }
  }
  const all = [...rows.values()];
  if (all.length) { const { error } = await db.from("cups").upsert(all, { onConflict: "window_id" }); if (error) return new Response(JSON.stringify({ ok: false, error: error.message }), { status: 500 }); }
  await db.from("cups").delete().lt("ends_at", new Date(now - 35 * 864e5).toISOString()).eq("source", "cito");
  return new Response(JSON.stringify({ ok: true, events: list.length, windows: all.length }), { headers: { "content-type": "application/json" } });
});
