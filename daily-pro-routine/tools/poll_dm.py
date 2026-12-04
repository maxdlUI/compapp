#!/usr/bin/env python3
"""DM every player about the Match Planner vote (owner, 3 Dec 2026), once.

Usage: python3 tools/poll_dm.py <players.json> [--send]
players.json: [{"discord_id": "...", "username": "..."}, ...] (from profiles, players the bot can reach).
Skips everyone who already voted (Discord poll or website, website voters passed in as "voted": true).
Without --send it only prints who would get the DM. The bot token is injected by the proxy.
"""
import json, sys, time, urllib.request

API = "https://discord.com/api/v10"
CH, MSG, GUILD = "1570387421269467186", "1578144758428074048", "1570385914096783381"
LINK = f"https://discord.com/channels/{GUILD}/{CH}/{MSG}"
END = 1796502600  # 5 Dec 2026 20:30 UTC

TEXT = """Hey {name}, we're deciding on the next big Repline update and want your vote.

**Match Planner**
• Full island map: every chest, rare chest, ammo box and vault, with how often each one spawns
• Replay breakdown: your route, every storm circle and every fight on a timeline
• Cup tracker: live cup leaderboards, your points per match and Power Rankings

Vote in Discord: {link}
or on Today: https://repline.pages.dev

The vote closes <t:{end}:F>."""


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bot x", "Content-Type": "application/json", "User-Agent": "ReplineBot (repline.pages.dev, 1)"})
    for _ in range(4):
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.5)
                continue
            return e.code, json.loads(e.read() or b"{}")
    return 429, {}


def discord_voters():
    ids = set()
    for n in range(1, 5):
        _, d = call("GET", f"/channels/{CH}/polls/{MSG}/answers/{n}?limit=100")
        ids |= {u["id"] for u in d.get("users", [])}
    return ids


def main():
    players = json.load(open(sys.argv[1]))
    send = "--send" in sys.argv
    skip = discord_voters()
    logf = sys.argv[1] + ".sent"  # ids already messaged, so a re-run never DMs anyone twice
    try: done = set(open(logf).read().split())
    except OSError: done = set()
    skip |= done
    sent = failed = skipped = 0
    for p in players:
        did = str(p.get("discord_id") or "")
        if not did or did in skip or p.get("voted"):
            skipped += 1
            continue
        name = (p.get("username") or "there").split("#")[0][:32]
        if not send:
            print("would DM", name)
            continue
        s, ch = call("POST", "/users/@me/channels", {"recipient_id": did})
        if s != 200:
            failed += 1; print("no dm channel", name, s); continue
        s, _ = call("POST", f"/channels/{ch['id']}/messages", {"content": TEXT.format(name=name, link=LINK, end=END), "allowed_mentions": {"parse": []}})
        if s == 200:
            sent += 1; open(logf, "a").write(did + "\n")
        else: failed += 1; print("dm failed", name, s)
        time.sleep(1.2)
    print(f"sent {sent}, failed {failed}, skipped {skipped}")


if __name__ == "__main__":
    main()
