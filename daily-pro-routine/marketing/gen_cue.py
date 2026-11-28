"""Builds <project>/index.html: "Focus Cue" (9:16, ~17 s). You know what to train -> a fight starts and it's gone ->
same old habits -> Repline calls it out mid fight (cursor + camera in the app, then the in-game callout "HEAD")
-> Did it -> three good days, locked in -> end card. Usage: python3 gen_cue.py <project dir>
(project/assets: off/on/run/fire/yes.jpg (2880x1800 shots of #cue), g1.mp4, slow.mp4 (g1 28.65-29.75 at half speed),
vo.wav (voice with a 1.6 s gap at 8.62 s), cuehead.wav (recorded cue word, radio filtered), tone.wav, click.wav,
kit sfx, gsap, font; ../words.json = alignment already shifted for the gap)"""
import json, os, sys, wave, contextlib

OUT = sys.argv[1]
W = [w for w in json.load(open(os.path.join(OUT, "..", "words.json"))) if not w[0].startswith("<") and w[0] != "</s>"]
W = [[w.split("(")[0], a, b] for w, a, b in W]
DUR = 17.1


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


def video(i, cls, a, b, src, ms=0):
    add(f'<video id="{i}" class="clip {cls}" src="assets/{src}.mp4" muted playsinline data-start="{a:.3f}" data-duration="{b - a:.3f}" data-media-start="{ms}"></video>')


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
            js(f'tl.fromTo("#{wid}", {{display: "none", opacity: 0, scale: 1.35}}, {{display: "inline-block", opacity: 1, scale: 1, duration: 0.1, ease: "back.out(2)"}}, {at:.3f});')
        h.append(f'<p class="ln l{li}">{" ".join(parts)}</p>')
    return "".join(h)


T = dict(b=t("then") - 0.08, c=t("same") - 0.1, d=t("so") - 0.08, e=t("mid") - 0.06, cue=8.72,
         f=t("one") - 0.1, g=t("three") - 0.1, h=t("focus") - 0.1)
CALL = T["cue"]          # soft tone, then the recorded cue word
HEAD = CALL + 0.38

# ---------- A: you know what to work on (focus card over a clean build)
video("ga", "full dim", 0, T["b"], "g1", 14.0)
js(f'tl.fromTo("#ga", {{scale: 1.16}}, {{scale: 1.04, duration: {T["b"]:.2f}, ease: "none"}}, 0);')
TILES = "".join(f'<i class="tile" id="tl{k}" style="--x:{(k % 3) * 33.34}%;--y:{(k // 3) * 50}%"></i>' for k in range(6))
CARD = ('<div class="fcard" id="fcard"><div class="fin"><small>TODAY\'S FOCUS</small><b><em></em>HEAD</b>'
        '<span>If I move, my crosshair sits at head height on the next angle.</span></div>' + TILES + '</div>')
add(f'<div id="cardw" class="cardw">{CARD}</div>')
js('tl.set("#cardw", {opacity: 0}, 0);')
ca = t("what") - 0.05
js(f'tl.set("#cardw", {{opacity: 1}}, {ca:.3f});')
js(f'tl.fromTo("#fcard", {{y: 120, rotationX: 55, scale: 0.8, opacity: 0}}, {{y: 0, rotationX: 0, scale: 1, opacity: 1, duration: 0.45, ease: "back.out(1.6)"}}, {ca:.3f});')
js(f'tl.to("#fcard", {{rotationY: -8, rotationX: 6, duration: {T["b"] - ca - 0.5:.2f}, ease: "sine.inOut"}}, {ca + 0.45:.3f});')
clip("ta", "txt hi", 0, T["b"], words([[("You", "you"), ("know", "know")], [("exactly", "exactly", 1, "inv")], [("what", "what"), ("to", "to", 1), ("work", "work"), ("on.", "on")]], "a"))

# ---------- B: a fight starts ... and it's gone (card shatters)
video("gb", "full dim2", T["b"], T["c"], "g1", 0.2)
js(f'tl.fromTo("#gb", {{scale: 1.05}}, {{scale: 1.3, duration: {T["c"] - T["b"]:.2f}, ease: "power1.in"}}, {T["b"]:.3f});')
gone = t("gone") - 0.04
js(f'tl.to("#fcard", {{rotationY: 0, rotationX: 0, x: 0, duration: 0.2}}, {T["b"]:.3f});')
for k in range(6):  # small shakes as the fight builds
    js(f'tl.to("#fcard", {{x: {(-1) ** k * (6 + 3 * k)}, duration: 0.05}}, {T["b"] + 0.25 + k * 0.17:.3f});')
js(f'tl.set("#fcard .fin", {{opacity: 0}}, {gone:.3f}); tl.set("#fcard .tile", {{opacity: 1}}, {gone:.3f});')
for k in range(6):
    dx, dy, r = [(-380, -260, -40), (40, -420, 25), (420, -240, 50), (-420, 300, -55), (-20, 460, 30), (400, 320, 45)][k]
    js(f'tl.to("#tl{k}", {{x: {dx}, y: {dy}, rotation: {r}, opacity: 0, scale: 0.7, duration: 0.55, ease: "power3.out"}}, {gone:.3f});')
js(f'tl.set("#cardw", {{opacity: 0}}, {T["c"]:.3f});')
clip("flash1", "flash", gone, gone + 0.25)
js(f'tl.fromTo("#flash1", {{opacity: 0.85}}, {{opacity: 0, duration: 0.25}}, {gone:.3f});')
clip("tb", "txt hi", T["b"], gone, words([[("Then", "then"), ("a", "a", 1), ("fight", "fight")], [("starts…", "starts")]], "b"))
clip("tb2", "txt", gone, T["c"], words([[("GONE.", "gone", 1, "inv huge")]], "b2"))

# ---------- C: same old habits (the same half second three times)
loop_a, loop_len = 26.0, (T["d"] - T["c"]) / 3
for k in range(3):
    a = T["c"] + k * loop_len
    video(f"gc{k}", "full dim", a, a + loop_len, "g1", loop_a)
    js(f'tl.fromTo("#gc{k}", {{scale: {1.05 + k * 0.08}}}, {{scale: {1.1 + k * 0.08}, duration: {loop_len:.2f}, ease: "none"}}, {a:.3f});')
    add(f'<div id="rx{k}" class="clip rx" data-start="{a:.3f}" data-duration="{loop_len:.3f}">REPLAY ×{k + 1}</div>')
LOOP = ('<svg class="loop" viewBox="0 0 200 200"><path id="lp" d="M100 22 A78 78 0 1 1 30 66" pathLength="1"/>'
        '<path id="lph" d="M12 40 L30 68 L60 56" pathLength="1"/></svg>')
clip("tc", "txt", T["c"], T["d"], LOOP + words([[("Same", "same"), ("old", "old")], [("habits.", "habits", 1, "inv big")]], "c"))
js(f'tl.fromTo("#lp", {{strokeDashoffset: 1}}, {{strokeDashoffset: 0, duration: 0.5, ease: "power2.out"}}, {T["c"]:.3f});')
js(f'tl.fromTo("#lph", {{strokeDashoffset: 1}}, {{strokeDashoffset: 0, duration: 0.15}}, {T["c"] + 0.45:.3f});')
js(f'tl.fromTo(".loop", {{rotation: 0}}, {{rotation: 360, duration: {T["d"] - T["c"]:.2f}, ease: "none", transformOrigin: "50% 50%"}}, {T["c"]:.3f});')

# ---------- D + F: the app, camera follows a Windows cursor
FX, FY = 540, 820


def cam(at, px, py, s, dur=0.45, ease="power3.inOut"):
    x, y = FX - px * s, FY - py * s
    if dur <= 0:
        js(f'tl.set("#cam", {{x: {x:.1f}, y: {y:.1f}, scale: {s}}}, {at:.3f});')
    else:
        js(f'tl.to("#cam", {{x: {x:.1f}, y: {y:.1f}, scale: {s}, duration: {dur}, ease: "{ease}"}}, {at:.3f});')


def cur(at, x, y, dur=0.4):
    js(f'tl.to("#cur", {{x: {x}, y: {y}, duration: {dur}, ease: "power2.inOut"}}, {at:.3f});')


CLICKS = []


def click(at, x, y, box=None):
    CLICKS.append(at)
    js(f'tl.to("#cur svg", {{scale: 0.82, duration: 0.06, yoyo: true, repeat: 1, transformOrigin: "0 0"}}, {at:.3f});')
    js(f'tl.set("#rip", {{x: {x}, y: {y}}}, {at:.3f});')
    js(f'tl.fromTo("#rip", {{opacity: 0.9, scale: 0.2}}, {{opacity: 0, scale: 1.6, duration: 0.4, ease: "power2.out"}}, {at:.3f});')
    if box:
        bx, by, bw, bh, r = box
        js(f'tl.set("#hl", {{x: {bx}, y: {by}, width: {bw}, height: {bh}, borderRadius: {r}}}, {at:.3f});')
        js(f'tl.fromTo("#hl", {{opacity: 1, scale: 1}}, {{opacity: 0, scale: 1.06, duration: 0.35, ease: "power2.out"}}, {at:.3f});')


SHOTS = ["off", "on", "run", "fire", "yes"]
CUR = ('<svg viewBox="0 0 24 36" width="46" height="69"><path d="M1.5 1.5 L1.5 28.5 L8 22.2 L12.4 32.6 L16.6 30.8 L12.3 20.6 L21.3 20.6 Z" '
       'fill="#fff" stroke="#000" stroke-width="1.6" stroke-linejoin="round"/></svg>')
APP = ('<div id="cam">' + "".join(f'<img id="s_{n}" class="shot" src="assets/{n}.jpg">' for n in SHOTS) +
       '<div id="hl" class="hl"></div><div id="rip" class="rip"></div><div id="cur">' + CUR + '</div></div>')
add(f'<div id="app" class="appw">{APP}</div>')
js('tl.set("#app", {opacity: 0}, 0); tl.set("#s_on, #s_run, #s_fire, #s_yes, #hl, #rip", {opacity: 0}, 0);')
show = lambda n, at: js(f'tl.set("#s_{n}", {{opacity: 1}}, {at:.3f});' + "".join(f'tl.set("#s_{o}", {{opacity: 0}}, {at:.3f});' for o in SHOTS if o != n))
d0, e0 = T["d"], T["e"]
js(f'tl.set("#app", {{opacity: 1}}, {d0:.3f}); tl.set("#app", {{opacity: 0}}, {e0:.3f});')
cam(d0, 640, 420, 0.74, 0)
js(f'tl.fromTo("#app", {{opacity: 0}}, {{opacity: 1, duration: 0.15}}, {d0:.3f});')
js(f'tl.set("#cur", {{x: 980, y: 700}}, {d0:.3f});')
sw = t("calls") - 0.02
cur(d0 + 0.12, 540, 349, sw - d0 - 0.16)
cam(d0 + 0.12, 560, 380, 1.7, sw - d0 - 0.1)
click(sw, 540, 349, (512, 330, 54, 34, 17))
show("on", sw + 0.04)
go = t("out") + 0.02
cur(sw + 0.12, 662, 672, go - sw - 0.16)
cam(sw + 0.12, 640, 560, 1.45, go - sw - 0.1)
click(go, 662, 672, (570, 643, 184, 58, 29))
show("run", go + 0.04)

clip("td", "cap", d0, e0, words([[("So", "so"), ("Repline", "repline")], [("calls", "calls"), ("it", "it"), ("out.", "out", 1, "inv")]], "d"))

# ---------- E: mid fight + the callout
video("ge", "full dim", e0, CALL, "g1", 27.6)
js(f'tl.fromTo("#ge", {{scale: 1.05}}, {{scale: 1.14, duration: {CALL - e0:.2f}, ease: "none"}}, {e0:.3f});')
f0 = T["f"]
video("gs", "full", CALL, f0, "slow", 0)
js(f'tl.fromTo("#gs", {{scale: 1.14, filter: "brightness(0.9)"}}, {{scale: 1.3, filter: "brightness(0.55)", duration: {f0 - CALL:.2f}, ease: "power1.out"}}, {CALL:.3f});')
clip("te", "txt lo", e0, CALL, words([[("Mid", "mid"), ("fight.", "fight", 2, "inv")]], "e"))
PANEL = '<div class="cuep" id="cuep"><i class="dot"></i><div><b>HEAD</b><span>If I move, my crosshair sits at head height on the next angle.</span></div></div>'
RET = '<div class="ret" id="ret"><i></i></div><div class="tgt" id="tgt">head height</div>'
clip("call", "callw", CALL, f0, PANEL + RET + '<p class="bigw" id="bigw">HEAD</p>')
js(f'tl.fromTo("#cuep", {{y: -260, scale: 0.9, opacity: 0}}, {{y: 0, scale: 1, opacity: 1, duration: 0.45, ease: "back.out(1.8)"}}, {CALL:.3f});')
js(f'tl.fromTo("#cuep .dot", {{boxShadow: "0 0 0 0 rgba(216,216,216,.9)"}}, {{boxShadow: "0 0 0 26px rgba(216,216,216,0)", duration: 0.9, repeat: 2, ease: "power2.out"}}, {CALL:.3f});')
js(f'tl.fromTo("#bigw", {{opacity: 0, scale: 2.4}}, {{opacity: 1, scale: 1, duration: 0.18, ease: "power4.out"}}, {HEAD:.3f});')
js(f'tl.to("#bigw", {{opacity: 0, scale: 0.85, duration: 0.25}}, {HEAD + 0.7:.3f});')
js(f'tl.fromTo("#ret", {{opacity: 0, scale: 1.8}}, {{opacity: 1, scale: 1, duration: 0.25, ease: "power3.out"}}, {HEAD + 0.05:.3f});')
js(f'tl.to("#ret", {{y: -150, duration: 0.45, ease: "power3.inOut"}}, {HEAD + 0.55:.3f});')
js(f'tl.fromTo("#tgt", {{opacity: 0, x: -20}}, {{opacity: 1, x: 0, duration: 0.2}}, {HEAD + 0.85:.3f});')
js(f'tl.fromTo("#call", {{x: 0}}, {{x: 10, duration: 0.04, yoyo: true, repeat: 3}}, {HEAD:.3f});')

# ---------- F: one word, you remember (back in the app: Did it)
g0 = T["g"]
add(f'<div id="app2" class="appw"><div id="cam2"><img id="s2_fire" class="shot" src="assets/fire.jpg"><img id="s2_yes" class="shot" src="assets/yes.jpg">'
    f'<div id="rip2" class="rip"></div><div id="cur2">{CUR}</div></div></div>')
js(f'tl.set("#app2", {{opacity: 0}}, 0); tl.set("#s2_yes, #rip2", {{opacity: 0}}, 0); tl.set("#app2", {{opacity: 1}}, {f0:.3f}); tl.set("#app2", {{opacity: 0}}, {g0:.3f});')


def cam2(at, px, py, s, dur=0.45, ease="power3.inOut"):
    x, y = FX - px * s, FY - py * s
    js((f'tl.set("#cam2", {{x: {x:.1f}, y: {y:.1f}, scale: {s}}}, {at:.3f});') if dur <= 0 else
       f'tl.to("#cam2", {{x: {x:.1f}, y: {y:.1f}, scale: {s}, duration: {dur}, ease: "{ease}"}}, {at:.3f});')


cam2(f0, 764, 526, 1.0, 0)
cam2(f0 + 0.02, 764, 560, 1.32, 0.5, "power2.out")
js(f'tl.set("#cur2", {{x: 1060, y: 820}}, {f0:.3f});')
yes = t("remember") + 0.05
js(f'tl.to("#cur2", {{x: 806, y: 672, duration: {yes - f0 - 0.1:.2f}, ease: "power2.inOut"}}, {f0 + 0.05:.3f});')
cam2(f0 + 0.55, 790, 640, 1.6, yes - f0 - 0.5)
CLICKS.append(yes)
js(f'tl.to("#cur2 svg", {{scale: 0.82, duration: 0.06, yoyo: true, repeat: 1, transformOrigin: "0 0"}}, {yes:.3f});')
js(f'tl.set("#rip2", {{x: 806, y: 672}}, {yes:.3f}); tl.fromTo("#rip2", {{opacity: 0.9, scale: 0.2}}, {{opacity: 0, scale: 1.6, duration: 0.4}}, {yes:.3f});')
js(f'tl.set("#s2_yes", {{opacity: 1}}, {yes + 0.04:.3f}); tl.set("#s2_fire", {{opacity: 0}}, {yes + 0.04:.3f});')
cam2(yes + 0.15, 700, 600, 1.25, 0.4)
clip("tf", "cap", f0, g0, words([[("One", "one"), ("word.", "word")], [("You", "you", 2), ("remember.", "remember", 1, "inv")]], "f"))

# ---------- G: three good days, locked in (white)
h0 = T["h"]
DAYS = "".join(f'<div class="day" id="dy{k}"><em>✓</em><span>Day {k + 1}</span></div>' for k in range(3))
LOCK = ('<svg class="lock" viewBox="0 0 120 150"><path id="shk" d="M30 70 V45 a30 30 0 0 1 60 0 V70" />'
        '<rect x="14" y="68" width="92" height="74" rx="16"/></svg>')
clip("sg", "white", g0, h0, f'<div class="days">{DAYS}</div><div class="lockw" id="lockw">{LOCK}<p class="stamp" id="stamp">LOCKED IN</p></div>')
clip("tg", "head", g0, h0, words([[("Three", "three"), ("good", "good"), ("days.", "days")]], "g"))
for k, key in enumerate(["three", "good", "days"]):
    at = t(key) - 0.02
    js(f'tl.fromTo("#dy{k}", {{opacity: 0, y: 40}}, {{opacity: 1, y: 0, duration: 0.18, ease: "power3.out"}}, {at:.3f});')
    js(f'tl.fromTo("#dy{k} em", {{scale: 0, backgroundColor: "#fff", color: "#fff"}}, {{scale: 1, backgroundColor: "#0a0a0a", color: "#fff", duration: 0.18, ease: "back.out(3)"}}, {at + 0.1:.3f});')
lk = t("locked") - 0.05
js(f'tl.to(".days", {{y: -140, scale: 0.8, duration: 0.3, ease: "power2.inOut"}}, {lk - 0.25:.3f});')
js(f'tl.fromTo("#lockw", {{opacity: 0, scale: 0.6}}, {{opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)"}}, {lk - 0.25:.3f});')
js(f'tl.fromTo("#shk", {{y: -26}}, {{y: 0, duration: 0.14, ease: "power4.in"}}, {lk + 0.05:.3f});')
js(f'tl.fromTo("#stamp", {{opacity: 0, scale: 2.2, rotation: -14}}, {{opacity: 1, scale: 1, rotation: -6, duration: 0.16, ease: "power4.in"}}, {lk + 0.1:.3f});')
js(f'tl.fromTo("#sg", {{x: 0}}, {{x: 10, duration: 0.04, yoyo: true, repeat: 1}}, {lk + 0.26:.3f});')

# ---------- H: end card
clip("sh", "white endc", h0, DUR, words([[("Focus", "focus", 1), ("Cue.", "cue")], [("It's", "its", 3), ("FREE.", "free", 1, "inv huge")]], "h") +
     '<p class="foot" id="foot">In-game Tools on Repline<br><b>repline.pages.dev</b></p>')
js(f'tl.fromTo("#foot", {{opacity: 0, y: 16}}, {{opacity: 1, y: 0, duration: 0.25}}, {t("its", 3) + 0.1:.3f});')

CUTS = [T["b"], T["c"], d0, e0, CALL, f0, g0, h0]
for a in CUTS:
    js(f'tl.fromTo("#root", {{x: 0}}, {{x: 9, duration: 0.035, yoyo: true, repeat: 1}}, {a:.3f});')

CSS = """
@font-face { font-family: "InterX"; src: url(assets/inter900.woff2) format("woff2"); font-weight: 100 900; }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1080px; height: 1920px; overflow: hidden; background: #000; }
#root { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: #000; color: #fff; font-family: "InterX", Arial, sans-serif; }
.clip { position: absolute; inset: 0; }
.full { width: 1080px; height: 1920px; object-fit: cover; }
.dim { filter: brightness(.5) saturate(1.1); }
.dim2 { filter: brightness(.6) saturate(1.2) contrast(1.1); }
.txt { display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; z-index: 5; padding: 0 50px; }
.txt.hi { justify-content: flex-start; padding-top: 250px; }
.txt.lo { justify-content: flex-end; padding-bottom: 300px; }
.ln { font-weight: 900; font-size: 118px; line-height: 1.05; letter-spacing: -0.04em; text-shadow: 0 6px 30px rgba(0,0,0,.45); }
.w { display: inline-block; position: relative; }
.big { font-size: 1.3em; }
.huge { font-size: 2.2em; line-height: 1; }
.inv { background: #fff; color: #0a0a0a; padding: 0 20px; margin: 8px 0; text-shadow: none; }
.flash { background: #fff; z-index: 6; }
.white { background: #fff; color: #0a0a0a; z-index: 2; }
.white .ln { text-shadow: none; }
.white .inv { background: #0a0a0a; color: #fff; }
.cardw { position: absolute; inset: 0; z-index: 4; perspective: 1400px; }
.fcard { position: absolute; left: 110px; top: 1010px; width: 860px; height: 380px; transform-style: preserve-3d; }
.fin, .tile { position: absolute; inset: 0; border-radius: 34px; background: rgba(22,22,24,.92); box-shadow: inset 0 0 0 3px #d8d8d8, 0 0 40px -6px rgba(255,255,255,.55), 0 30px 60px rgba(0,0,0,.5); }
.fin { display: flex; flex-direction: column; justify-content: center; padding: 0 56px; gap: 10px; }
.fin small { font-size: 28px; font-weight: 800; letter-spacing: 0.2em; color: #a1a1a6; }
.fin b { font-size: 120px; font-weight: 900; letter-spacing: 0.04em; line-height: 1; display: flex; align-items: center; gap: 26px; }
.fin b em { width: 26px; height: 26px; border-radius: 50%; background: #fff; }
.fin span { font-size: 32px; font-weight: 600; color: #c7c7cc; line-height: 1.3; }
.tile { opacity: 0; clip-path: inset(var(--y) calc(100% - var(--x) - 33.34%) calc(100% - var(--y) - 50%) var(--x)); }
.rx { z-index: 6; top: 200px; bottom: auto; left: 0; right: 0; height: 70px; text-align: center; font-size: 40px; font-weight: 900; letter-spacing: 0.25em; color: #fff; opacity: .85; }
.loop { position: absolute; left: 240px; top: 660px; width: 600px; height: 600px; opacity: .35; }
.loop path { fill: none; stroke: #fff; stroke-width: 8; stroke-linecap: round; stroke-linejoin: round; stroke-dasharray: 1; }
.appw { position: absolute; inset: 0; overflow: hidden; background: #000; z-index: 3; perspective: 1600px; }
#cam, #cam2 { position: absolute; left: 0; top: 0; width: 1440px; height: 900px; transform-origin: 0 0; }
.shot { position: absolute; left: 0; top: 0; width: 1440px; height: 900px; border-radius: 6px; }
.hl, .rip { position: absolute; left: 0; top: 0; pointer-events: none; }
.hl { border: 4px solid #fff; box-shadow: 0 0 40px rgba(255,255,255,.6); transform-origin: 50% 50%; }
.rip { width: 90px; height: 90px; margin: -45px 0 0 -45px; border-radius: 50%; border: 5px solid #fff; background: rgba(255,255,255,.25); }
#cur, #cur2 { position: absolute; left: 0; top: 0; z-index: 9; filter: drop-shadow(0 6px 10px rgba(0,0,0,.55)); }
#cur svg, #cur2 svg { display: block; }
.callw { z-index: 5; }
.cuep { position: absolute; left: 90px; right: 90px; top: 230px; display: grid; grid-template-columns: auto 1fr; gap: 30px; align-items: center; padding: 34px 40px;
  border-radius: 40px; background: rgba(29,29,31,.95); box-shadow: inset 0 0 0 3px #d8d8d8, 0 0 40px -6px rgba(216,216,216,.8), 0 30px 60px rgba(0,0,0,.5); }
.cuep .dot { width: 30px; height: 30px; border-radius: 50%; background: #d8d8d8; }
.cuep b { display: block; font-size: 84px; font-weight: 900; letter-spacing: .06em; line-height: 1; }
.cuep span { display: block; font-size: 30px; color: #a1a1a6; line-height: 1.3; margin-top: 10px; font-weight: 600; }
.bigw { position: absolute; left: 0; right: 0; top: 1330px; text-align: center; font-size: 230px; font-weight: 900; letter-spacing: 0.06em; text-shadow: 0 10px 50px rgba(0,0,0,.6); }
.ret { position: absolute; left: 470px; top: 890px; width: 140px; height: 140px; border-radius: 50%; border: 6px solid #fff; box-shadow: 0 0 30px rgba(255,255,255,.7); }
.ret i { position: absolute; left: 60px; top: 60px; width: 8px; height: 8px; border-radius: 50%; background: #fff; }
.tgt { position: absolute; left: 640px; top: 760px; font-size: 38px; font-weight: 900; background: #fff; color: #0a0a0a; padding: 8px 18px; border-radius: 12px; }
.cap { z-index: 6; top: auto; bottom: 0; height: 640px; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center;
  background: linear-gradient(to bottom, rgba(0,0,0,0), rgba(0,0,0,.85) 30%, #000 60%); padding-top: 120px; }
.cap .ln { font-size: 104px; }
.head { z-index: 4; color: #0a0a0a; top: 250px; bottom: auto; height: 300px; display: flex; flex-direction: column; align-items: center; text-align: center; }
.head .ln { text-shadow: none; }
.days { position: absolute; left: 110px; right: 110px; top: 780px; display: flex; justify-content: space-between; transform-origin: 50% 0; }
.day { display: flex; flex-direction: column; align-items: center; gap: 18px; }
.day em { width: 200px; height: 200px; border-radius: 50%; border: 8px solid #0a0a0a; display: grid; place-items: center; font-style: normal; font-size: 100px; }
.day span { font-size: 40px; font-weight: 800; color: #6b6b70; }
.lockw { position: absolute; left: 0; right: 0; top: 1020px; display: flex; flex-direction: column; align-items: center; gap: 30px; }
.lock { width: 200px; height: 250px; }
.lock path { fill: none; stroke: #0a0a0a; stroke-width: 14; stroke-linecap: round; }
.lock rect { fill: #0a0a0a; }
.stamp { font-size: 140px; font-weight: 900; letter-spacing: -0.02em; background: #0a0a0a; color: #fff; padding: 0 30px; }
.endc { display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }
.endc .ln { font-size: 140px; }
.foot { position: absolute; bottom: 250px; left: 0; right: 0; font-weight: 700; font-size: 44px; color: #6b6b70; line-height: 1.35; }
.foot b { color: #0a0a0a; font-weight: 900; }
"""

A = os.path.join(OUT, "assets")
DURS = {}
for f in os.listdir(A):
    if f.endswith(".wav"):
        with contextlib.closing(wave.open(os.path.join(A, f))) as w:
            DURS[f[:-4]] = w.getnframes() / w.getframerate()
SND = [("whoosh", a - 0.06, .3) for a in [T["b"], d0, e0, f0, g0]]
SND += [("impact", 0.0, .45), ("riser", T["b"], .2), ("boom", gone - 0.02, .5), ("impact", gone, .4),
        ("tick", T["c"], .3), ("tick", T["c"] + loop_len, .3), ("tick", T["c"] + 2 * loop_len, .3),
        ("whoosh2", CALL - 0.1, .4), ("tone", CALL, .9), ("cuehead", HEAD, 1.0), ("impact", HEAD, .3),
        ("ding", yes + 0.02, .25), ("tick", t("three") - 0.02, .3), ("tick", t("good") - 0.02, .3), ("tick", t("days") - 0.02, .3),
        ("impact", lk + 0.12, .55), ("impact", h0, .45)]
SND += [("click", a - 0.01, .9) for a in CLICKS]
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
print({k: round(v, 2) for k, v in T.items()}, "clicks", [round(c, 2) for c in CLICKS])
