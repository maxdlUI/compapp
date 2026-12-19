// Discord community bot (051_discord_community.sql). Called by pg_cron with x-cron-key, body {mode}:
//   ranks: give each member the rank role for their Elo (Rookie … Elite), only changes are sent (table discord_ranks;
//          a player without a row only gets the PUT; old onboarding Grinder roles were cleaned up once on 19 Dec 2026)
//   week:  Top 3 of last week (Mon–Sun, Berlin) in #leaderboard     month: Top 10 of last month
//   cups:  today's cups (next 24 h) in #cups, cash cups first, times as Discord timestamps (each reader sees local time)
// Secrets: DISCORD_BOT_TOKEN. Deploy with verify_jwt = false (the cron key is checked here).
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const BOT = Deno.env.get("DISCORD_BOT_TOKEN") || "";
const API = "https://discord.com/api/v10";
const GUILD = "1570385914096783381";
const CH_BOARD = "1583640237098410267", CH_CUPS = "1583640244941758575";
const SITE = "https://repline.pages.dev";
const ROLES: Record<string, string> = {
  Rookie: "1583640056684482611", Grinder: "1570387332035514432", Contender: "1583640053794738297",
  "Semi-Pro": "1583640050778771517", Pro: "1583640043593924618", Elite: "1583640040096006450",
};
const COL = 0xf5f5f7;
const out = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "Content-Type": "application/json" } });
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function cronOk(req: Request) {
  const k = req.headers.get("x-cron-key") || "";
  if (!k) return false;
  const { data } = await db.rpc("check_cron_key", { k });
  return data === true;
}
async function dc(method: string, path: string, body?: unknown): Promise<Response> {
  for (let i = 0; i < 4; i++) {
    const r = await fetch(API + path, { method, headers: { Authorization: `Bot ${BOT}`, "Content-Type": "application/json", "X-Audit-Log-Reason": "Repline community bot" }, body: body === undefined ? undefined : JSON.stringify(body) });
    if (r.status !== 429) return r;
    const j = await r.json().catch(() => ({}));
    await sleep(((j as any).retry_after || 1) * 1000 + 200);
  }
  return new Response(null, { status: 429 });
}
const berlinDay = (d = new Date()) => new Date(d.toLocaleString("en-US", { timeZone: "Europe/Berlin" }));
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const clip = (s: unknown, n: number) => String(s ?? "").replace(/[*_`~|>@#]/g, "").slice(0, n);
const mins = (m: number) => m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`;

async function ranks() {
  const { data, error } = await db.rpc("community_rank_changes");
  if (error) return { error: error.message };
  let done = 0, gone = 0;
  for (const p of (data || []).slice(0, 60)) {
    const role = ROLES[p.rank];
    const r = await dc("PUT", `/guilds/${GUILD}/members/${p.discord_id}/roles/${role}`);
    if (r.status === 404) { gone++; await db.from("discord_ranks").upsert({ user_id: p.user_id, rank: p.rank, synced_at: new Date().toISOString() }); continue; } // not on the server
    if (!r.ok) continue;
    if (p.prev && p.prev !== p.rank && ROLES[p.prev]) await dc("DELETE", `/guilds/${GUILD}/members/${p.discord_id}/roles/${ROLES[p.prev]}`);
    await db.from("discord_ranks").upsert({ user_id: p.user_id, rank: p.rank, synced_at: new Date().toISOString() });
    done++;
  }
  return { changed: done, not_member: gone, left: Math.max(0, (data || []).length - 60) };
}

function who(r: any) { return r.discord_id ? `<@${r.discord_id}>` : `**${clip(r.username || "player", 32)}**`; }

async function week() {
  const t = berlinDay(); const dow = (t.getDay() + 6) % 7; // 0 = Monday
  const thisMon = new Date(t); thisMon.setDate(t.getDate() - dow);
  const lastMon = new Date(thisMon); lastMon.setDate(thisMon.getDate() - 7);
  const { data } = await db.rpc("community_top", { d0: iso(lastMon), d1: iso(thisMon), n: 3 });
  if (!data?.length) return { posted: false };
  const medal = ["🥇", "🥈", "🥉"];
  const lines = data.map((r: any) => `${medal[Number(r.rk) - 1] || "·"} ${who(r)} · ${mins(Number(r.minutes))}`).join("\n");
  const end = new Date(thisMon); end.setDate(thisMon.getDate() - 1);
  const wk = `${lastMon.getDate()} ${lastMon.toLocaleString("en-GB", { month: "short" })} – ${end.getDate()} ${end.toLocaleString("en-GB", { month: "short" })}`;
  const r = await dc("POST", `/channels/${CH_BOARD}/messages`, {
    embeds: [{ color: COL, title: `Top 3 of the week · ${wk}`, description: `${lines}\n\nMost training minutes last week. Every minute counts, a new week starts now.` }],
    components: [{ type: 1, components: [{ type: 2, style: 5, label: "Open the leaderboard", url: `${SITE}/?src=discord#board` }] }],
    allowed_mentions: { users: data.filter((x: any) => x.discord_id).map((x: any) => String(x.discord_id)) },
  });
  return { posted: r.ok };
}

async function month() {
  const t = berlinDay();
  const m1 = new Date(t.getFullYear(), t.getMonth(), 1), m0 = new Date(t.getFullYear(), t.getMonth() - 1, 1);
  const { data } = await db.rpc("community_top", { d0: iso(m0), d1: iso(m1), n: 10 });
  if (!data?.length) return { posted: false };
  const prize = (k: number) => k === 1 ? "3 months Pro" : k <= 3 ? "1 month Pro" : "1 month Standard";
  const lines = data.map((r: any) => `**#${r.rk}** ${who(r)} · ${mins(Number(r.minutes))} · ${prize(Number(r.rk))}`).join("\n");
  const name = m0.toLocaleString("en-GB", { month: "long", year: "numeric" });
  const r = await dc("POST", `/channels/${CH_BOARD}/messages`, {
    embeds: [{ color: COL, title: `Winners · ${name}`, description: `${lines}\n\nThe prize is added to your account when you open Repline.` }],
    components: [{ type: 1, components: [{ type: 2, style: 5, label: "Open Repline", url: `${SITE}/?src=discord#board` }] }],
    allowed_mentions: { users: data.filter((x: any) => x.discord_id).map((x: any) => String(x.discord_id)) },
  });
  return { posted: r.ok };
}

const tier = (n: string) => /mobile|test/i.test(n) ? 4 : /ranked|evaluation/i.test(n) ? 3
  : /cash|fight night|playstation|xbox|\bmajor\b|grand royale|division|qualifier|final/i.test(n) ? 0 : 1;
const REG = ["EU", "NA", "NAC", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"];

async function cups() {
  const now = Date.now();
  const { data } = await db.from("cups").select("event_id, name, region, starts_at").gte("starts_at", new Date(now).toISOString())
    .lt("starts_at", new Date(now + 24 * 3600000).toISOString()).order("starts_at").limit(500);
  const ev = new Map<string, { name: string; t: number; reg: Map<string, number> }>();
  for (const c of data || []) {
    if (tier(c.name) >= 3) continue;
    const k = c.name.trim().toLowerCase();
    const e = ev.get(k) || { name: c.name, t: Infinity, reg: new Map() };
    const s = Date.parse(c.starts_at);
    if (!e.reg.has(c.region) || s < e.reg.get(c.region)!) e.reg.set(c.region, s);
    e.t = Math.min(e.t, s); ev.set(k, e);
  }
  const list = [...ev.values()].sort((a, b) => tier(a.name) - tier(b.name) || a.t - b.t).slice(0, 10);
  if (!list.length) return { posted: false };
  const lines = list.map((e) => {
    const regs = REG.filter((r) => e.reg.has(r)).map((r) => `${r} <t:${Math.floor(e.reg.get(r)! / 1000)}:t>`).join(" · ");
    return `${tier(e.name) === 0 ? "💰 " : ""}**${clip(e.name, 80)}**\n${regs}`;
  }).join("\n\n");
  const r = await dc("POST", `/channels/${CH_CUPS}/messages`, {
    embeds: [{ color: COL, title: `Cups in the next 24 h`, description: `${lines}\n\nTimes are in your local time. Warm up 45 min before with Cup warm-up.`.slice(0, 4000) }],
    components: [{ type: 1, components: [{ type: 2, style: 5, label: "Cup warm-up", url: `${SITE}/?src=discord` }] }],
    allowed_mentions: { parse: [] },
  });
  return { posted: r.ok, cups: list.length };
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return out({ error: "method" }, 405);
  if (!(await cronOk(req))) return out({ error: "forbidden" }, 403);
  if (!BOT) return out({ error: "no_bot" }, 500);
  let body: any = {}; try { body = await req.json(); } catch { /* ignore */ }
  const mode = String(body.mode || "");
  try {
    if (mode === "ranks") return out(await ranks());
    if (mode === "week") return out(await week());
    if (mode === "month") return out(await month());
    if (mode === "cups") return out(await cups());
  } catch (e) { return out({ error: String(e).slice(0, 200) }, 500); }
  return out({ error: "mode" }, 400);
});
