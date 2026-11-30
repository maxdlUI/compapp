"""Builds <project>/index.html: "Rate these edits 1-10" (Edits Part 3, 9:16, ~13.6 s).
Built on our own numbers: the best posts were full-screen gameplay tips with a clear task (Edits Part 1 1.2K, Coach 1.6K),
the app-demo posts were the weakest (243 / 279). So: gameplay the whole time, a rating hook that asks for a comment,
three timed drills (Quick Start), Repline only as the small timer chip, no outro, ends in the gameplay so it loops.
Usage: python3 gen_rate.py <project dir>   (project/assets: g1-3.mp4, vo.wav, music.wav, kit sfx, gsap, font; ../words.json)"""
import json, os, sys, wave, contextlib

OUT = sys.argv[1]
W = [w for w in json.load(open(os.path.join(OUT, "..", "words.json"))) if not w[0].startswith("<") and w[0] != "</s>"]
W = [[w.split("(")[0], a, b] for w, a, b in W]
DUR = 13.6


def t(word, n=1):
    k = 0
    for w, a, b in W:
        if w == word:
            k += 1
            if k == n:
                return a
    raise KeyError(word)


els, tl = [], []
add, js = els.append, tl.append


def clip(i, cls, a, b, inner=""):
    add(f'<div id="{i}" class="clip {cls}" data-start="{a:.3f}" data-duration="{b - a:.3f}">{inner}</div>')


def video(i, a, b, src, ms, z0=1.06, z1=1.14):
    add(f'<video id="{i}" class="clip full" src="assets/{src}.mp4" muted playsinline data-start="{a:.3f}" data-duration="{b - a:.3f}" data-media-start="{ms}"></video>')
    js(f'tl.fromTo("#{i}", {{scale: {z0}}}, {{scale: {z1}, duration: {b - a:.2f}, ease: "none"}}, {a:.3f});')


def words(lines, sid):
    h = []
    for li, line in enumerate(lines):
        parts = []
        for wi, it in enumerate(line):
            txt, key = it[0], it[1]
            n = it[2] if len(it) > 2 else 1
            cls = it[3] if len(it) > 3 else ""
            wid = f"{sid}w{li}_{wi}"
            parts.append(f'<span id="{wid}" class="w {cls}">{txt}</span>')
            at = max(0, t(key, n) - 0.04)
            js(f'tl.fromTo("#{wid}", {{display: "none", opacity: 0, scale: 1.4}}, {{display: "inline-block", opacity: 1, scale: 1, duration: 0.1, ease: "back.out(2)"}}, {at:.3f});')
        h.append(f'<p class="ln l{li}">{" ".join(parts)}</p>')
    return "".join(h)


B = t("under") - 0.1          # "Under eight? Do this every day."
C1 = t("edit") - 0.12      # step 1
C2 = t("freebuild") - 0.1     # step 2
C3 = t("piece") - 0.1         # step 3
D = t("now") - 0.04           # comment your number (words pop a beat early so the screen is never empty)

# gameplay (checked windows: g3 28.6-31.2 counter 25->29 clean; g3 9.0-11.9 clean edit wall; g2 35.3-38.3 freebuild;
# g1 0.6-2.4 (close fight, enemy in view) and 30.0-32.2 build fights, all at speed, no menus)
video("v1", 0, B, "g3", 28.6, 1.18, 1.05)
video("v2", B, C1, "g3", 30.9, 1.05, 1.16)
video("v3", C1, C2, "g3", 9.0)
video("v4", C2, C3, "g2", 35.3)
video("v5", C3, D, "g1", 0.6)
video("v6", D, DUR, "g1", 30.0, 1.05, 1.18)
add('<div class="clip shade"></div>')

# series tag, always on
add('<div class="clip tagw"><span class="tag">EDITS · PART 3</span></div>')

# A: hook + the 1-10 scale
SCALE = '<div class="scale" id="{id}">' + "".join(f'<i id="{{id}}{n}">{n}</i>' for n in range(1, 11)) + '</div>'
# the whole hook stands from frame 1 (scroll stop + cover), a punch zoom instead of word pops
clip("ta", "txt", 0, B, '<p class="ln">RATE THESE</p><p class="ln"><span class="w inv big" id="hk">EDITS</span></p>' + SCALE.format(id="sa"))
js('tl.fromTo("#ta .ln", {scale: 1.08}, {scale: 1, duration: 0.25, ease: "power3.out"}, 0);')
js(f'tl.fromTo("#hk", {{scale: 1}}, {{scale: 1.12, duration: 0.08, yoyo: true, repeat: 1}}, {t("edits"):.3f});')
js(f'tl.fromTo("#sa", {{opacity: 0, y: 30}}, {{opacity: 1, y: 0, duration: 0.2, ease: "power3.out"}}, {t("one") - 0.1:.3f});')
for n in range(1, 11):
    at = t("one") + (t("ten") - t("one") + 0.25) * (n - 1) / 9
    js(f'tl.fromTo("#sa{n}", {{backgroundColor: "rgba(0,0,0,.55)", color: "#fff", scale: 1}}, {{backgroundColor: "#fff", color: "#000", scale: 1.12, duration: 0.06}}, {at:.3f});')
    js(f'tl.to("#sa{n}", {{backgroundColor: "rgba(0,0,0,.55)", color: "#fff", scale: 1, duration: 0.12}}, {at + 0.08:.3f});')

# B: under 8? do this every day
clip("tb", "txt", B, C1, words([[("UNDER", "under"), ("8?", "eight", 1, "inv big")], [("DO", "do"), ("THIS", "this")], [("EVERY", "every"), ("DAY", "day")]], "b") + SCALE.format(id="sb"))
for n in range(1, 11):
    on = n < 8
    js(f'tl.set("#sb{n}", {{backgroundColor: "{"#fff" if on else "rgba(0,0,0,.55)"}", color: "{"#000" if on else "rgba(255,255,255,.35)"}"}}, {B:.3f});')
js(f'tl.fromTo("#sb", {{opacity: 1}}, {{opacity: 0, duration: 0.2}}, {t("do") - 0.05:.3f});')
js(f'tl.fromTo("#sb8, #sb9, #sb10", {{x: 0}}, {{x: 6, duration: 0.05, yoyo: true, repeat: 3}}, {t("eight"):.3f});')


# C: three steps, each with the Repline timer chip counting down from 5:00
def step(sid, a, b, n, name, sub_words):
    chip = (f'<div class="chip" id="ch{sid}"><span class="ring"><svg viewBox="0 0 40 40"><circle cx="20" cy="20" r="16"/>'
            f'<circle class="p" id="pr{sid}" cx="20" cy="20" r="16" pathLength="1"/></svg><b>{n}/3</b></span>'
            f'<span class="cn"><small>REPLINE · SET {n} OF 3</small><b>{name}</b></span><em id="tm{sid}">5:00</em></div>')
    head = f'<p class="num" id="nm{sid}"><span class="inv">5 MIN</span></p><p class="nm" id="na{sid}">{name.upper()}</p>'
    clip(f"k{sid}", "txt step", a, b, head + words([sub_words], f"s{sid}") + chip)
    js(f'tl.fromTo("#nm{sid}", {{opacity: 0, scale: 1.6}}, {{opacity: 1, scale: 1, duration: 0.16, ease: "back.out(2)"}}, {a:.3f});')
    js(f'tl.fromTo("#na{sid}", {{opacity: 0, y: 20}}, {{opacity: 1, y: 0, duration: 0.16}}, {a + 0.08:.3f});')
    js(f'tl.fromTo("#ch{sid}", {{opacity: 0, y: 40}}, {{opacity: 1, y: 0, duration: 0.25, ease: "power3.out"}}, {a + 0.1:.3f});')
    js(f'tl.fromTo("#pr{sid}", {{strokeDashoffset: 0}}, {{strokeDashoffset: 0.012 * {(b - a):.2f}, duration: {b - a:.2f}, ease: "none"}}, {a:.3f});')
    for s in range(1, int(b - a) + 1):
        js(f'tl.set("#tm{sid}", {{textContent: "4:{60 - s:02d}"}}, {a + s:.3f});')


step("1", C1, C2, 1, "Edit wall", [("CLEAN", "clean"), ("FIRST.", "first", 1, "inv")])
step("2", C2, C3, 2, "Freebuild", [("ZERO", "zero"), ("MISEDITS.", "misedits", 1, "inv")])
step("3", C3, D, 3, "Piece control", [("WALLS", "piece"), ("+", "control"), ("CONES.", "control", 1, "inv")])

# D: comment your number (stays on gameplay, cuts back into the hook = loop)
clip("td", "txt", D, DUR, words([[("COMMENT", "now"), ("YOUR", "comment")], [("NUMBER", "your", 1, "inv big")]], "d") + SCALE.format(id="sd") + '<p class="down" id="down">↓</p>')
js(f'tl.fromTo("#sd", {{opacity: 0, y: 30}}, {{opacity: 1, y: 0, duration: 0.2}}, {t("number"):.3f});')
js(f'tl.fromTo("#down", {{opacity: 0, y: -20}}, {{opacity: 1, y: 0, duration: 0.25, repeat: 3, yoyo: true}}, {t("number") + 0.15:.3f});')

CUTS = [B, C1, C2, C3, D]
for a in CUTS:
    js(f'tl.fromTo("#root", {{x: 0}}, {{x: 9, duration: 0.035, yoyo: true, repeat: 1}}, {a:.3f});')

CSS = """
@font-face { font-family: "InterX"; src: url(assets/inter900.woff2) format("woff2"); font-weight: 100 900; }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1080px; height: 1920px; overflow: hidden; background: #000; }
#root { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: #000; color: #fff; font-family: "InterX", Arial, sans-serif; }
.clip { position: absolute; inset: 0; }
.full { width: 1080px; height: 1920px; object-fit: cover; }
.shade { z-index: 2; background: linear-gradient(180deg, rgba(0,0,0,.62) 0%, rgba(0,0,0,.25) 38%, rgba(0,0,0,0) 55%, rgba(0,0,0,0) 78%, rgba(0,0,0,.35) 100%); }
.tagw { z-index: 6; }
.tag { position: absolute; left: 60px; top: 120px; font-size: 32px; font-weight: 900; letter-spacing: .16em; color: #fff; background: rgba(0,0,0,.55); border: 2px solid rgba(255,255,255,.7); padding: 8px 18px; border-radius: 12px; }
.txt { z-index: 5; display: flex; flex-direction: column; align-items: center; text-align: center; padding: 250px 70px 0; }
.ln { font-weight: 900; font-size: 122px; line-height: 1.0; letter-spacing: -0.035em; text-shadow: 0 6px 26px rgba(0,0,0,.6); }
.w { display: inline-block; }
.big { font-size: 1.3em; }
.inv { display: inline-block; background: #fff; color: #000; padding: 2px 22px; margin: 8px 0; text-shadow: none; border-radius: 8px; }
.scale { display: flex; gap: 12px; margin-top: 46px; }
.scale i { font-style: normal; width: 78px; height: 92px; border-radius: 16px; display: grid; place-items: center; font-size: 46px; font-weight: 900; background: rgba(0,0,0,.55); color: #fff; box-shadow: inset 0 0 0 3px rgba(255,255,255,.85); }
.step { padding-top: 240px; }
.num { font-size: 170px; font-weight: 900; letter-spacing: -0.04em; line-height: 1; }
.num .inv { padding: 4px 30px; }
.nm { font-size: 92px; font-weight: 900; letter-spacing: -0.03em; margin: 18px 0 10px; text-shadow: 0 6px 26px rgba(0,0,0,.6); }
.step .ln { font-size: 84px; }
.chip { position: absolute; left: 90px; right: 210px; top: 1300px; display: grid; grid-template-columns: auto 1fr auto; gap: 22px; align-items: center; padding: 22px 28px; border-radius: 30px;
  background: rgba(16,16,18,.86); box-shadow: inset 0 0 0 2px rgba(255,255,255,.22), 0 20px 50px rgba(0,0,0,.5); text-align: left; }
.ring { position: relative; width: 84px; height: 84px; }
.ring svg { width: 84px; height: 84px; transform: rotate(-90deg); }
.ring circle { fill: none; stroke: rgba(255,255,255,.18); stroke-width: 4; }
.ring circle.p { stroke: #fff; stroke-dasharray: 1; stroke-linecap: round; }
.ring b { position: absolute; inset: 0; display: grid; place-items: center; font-size: 24px; font-weight: 900; }
.cn small { display: block; font-size: 22px; font-weight: 800; letter-spacing: .14em; color: #a1a1a6; }
.cn b { display: block; font-size: 44px; font-weight: 900; letter-spacing: -0.02em; }
.chip em { font-style: normal; font-size: 60px; font-weight: 900; font-variant-numeric: tabular-nums; }
.down { font-size: 130px; font-weight: 900; margin-top: 20px; text-shadow: 0 6px 26px rgba(0,0,0,.6); }
"""

A = os.path.join(OUT, "assets")
DURS = {}
for f in os.listdir(A):
    if f.endswith(".wav"):
        with contextlib.closing(wave.open(os.path.join(A, f))) as w:
            DURS[f[:-4]] = w.getnframes() / w.getframerate()
SND = [("whoosh", a - 0.06, .3) for a in CUTS]
SND += [("impact", 0.0, .5), ("impact", t("edits") - 0.03, .35), ("impact", t("eight") - 0.03, .45),
        ("tick", C1 + 0.02, .35), ("tick", C2 + 0.02, .35), ("tick", C3 + 0.02, .35),
        ("tick", t("first") - 0.02, .25), ("tick", t("misedits") - 0.02, .25), ("ding", t("number") - 0.02, .3)]
SND += [("tick", t("one") + (t("ten") - t("one") + 0.25) * k / 9, .12) for k in range(10)]
audio = [f'<audio id="vo" class="clip" src="assets/vo.wav" data-start="0" data-duration="{min(DUR, DURS["vo"]):.3f}" data-volume="1"></audio>',
         f'<audio id="mu" class="clip" src="assets/music.wav" data-start="0" data-duration="{DUR}" data-volume="0.2"></audio>']
for i, (n, a, v) in enumerate(SND):
    a = max(0, a)
    audio.append(f'<audio id="fx{i}" class="clip" src="assets/{n}.wav" data-start="{a:.3f}" data-duration="{min(DURS[n], DUR - a):.3f}" data-volume="{v}"></audio>')

page = f'''<!doctype html>
<html lang="en" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="assets/gsap.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
{chr(10).join(els)}
{chr(10).join(audio)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tl)}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
'''
open(os.path.join(OUT, "index.html"), "w").write(page)
print({"B": round(B, 2), "C1": round(C1, 2), "C2": round(C2, 2), "C3": round(C3, 2), "D": round(D, 2)})
