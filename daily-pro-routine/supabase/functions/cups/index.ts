// Cup calendar sync (029_cups.sql). The database calls this every 2 hours with x-cron-key.
// Reads upcoming Fortnite cups from Cito API (free plan: 500 calls a month, so never call it more often),
// writes every time window of the last 35 and next 21 days into public.cups (the past ones let the app show weekly
// cups as "expected" before Epic lists them, Epic only lists a few days ahead) and removes older windows.
// Secrets: CITO_API_KEY. Deploy with verify_jwt = false (the cron key is checked here).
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

Deno.serve(async (req) => {
  if (!(await cronOk(req))) return new Response("forbidden", { status: 403 });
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
