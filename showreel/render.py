"""15 s motion showreel, 1920x1080 @ 60 fps, drawn entirely with pycairo + numpy."""
import math
import sys
import numpy as np
import cairo

W, H = 1920, 1080
CX, CY = W / 2, H / 2
FPS = 60
DUR = 15.0
BEAT = 60 / 128
S = [i * 4 * BEAT for i in range(9)]  # scene starts: 0,1.875,...,15
BG = (0.035, 0.035, 0.04)
FG = (0.96, 0.96, 0.97)
GREY = (0.55, 0.55, 0.57)
TAU = 2 * math.pi

KICKS = [b * BEAT for b in list(range(4, 27)) + [28]]


def face(name):
    return cairo.ToyFontFace(name, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)


F_BLACK = face("Inter Black")
F_XLIGHT = face("Inter ExtraLight")
F_LIGHT = face("Inter Light")
F_MED = face("Inter Medium")
F_MONO = face("JetBrains Mono")
CAP = 0.727  # Inter cap height / em


# ------------------------------------------------------------------ easing
def cl(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def prog(t, a, b):
    return cl((t - a) / (b - a))


def oexpo(x):
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def iexpo(x):
    return 0.0 if x <= 0 else 2 ** (10 * (x - 1))


def ioexpo(x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return 2 ** (20 * x - 10) / 2 if x < 0.5 else (2 - 2 ** (-20 * x + 10)) / 2


def iocubic(x):
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def oback(x, s=1.9):
    x -= 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def spring(x, f=3.2, d=6.0):
    if x <= 0:
        return 0.0
    return 1 - math.exp(-d * x) * math.cos(f * TAU * x)


def lerp(a, b, u):
    return a + (b - a) * u


def kick_env(t, k=9.0):
    e = 0.0
    for kt in KICKS:
        if kt <= t:
            e = max(e, math.exp(-(t - kt) * k))
    return e


def hsh(i):
    return (math.sin(i * 127.1 + 311.7) * 43758.5453) % 1.0


# ------------------------------------------------------------------ text
def layout(ctx, text, size, fc, tracking=0.0):
    ctx.set_font_face(fc)
    ctx.set_font_size(size)
    out = []
    x = 0.0
    for ch in text:
        adv = ctx.text_extents(ch).x_advance
        out.append((ch, x, adv))
        x += adv + tracking
    return out, x - tracking


def text(ctx, s, x, y, size, fc, align=0.0, tracking=0.0, rgb=FG, a=1.0):
    lay, w = layout(ctx, s, size, fc, tracking)
    x0 = x - w * align
    ctx.set_source_rgba(*rgb, a)
    for ch, ox, _ in lay:
        ctx.move_to(x0 + ox, y)
        ctx.show_text(ch)
    return w


def rrect(ctx, x, y, w, h, r):
    r = max(0.0, min(r, w / 2, h / 2))
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def fill_bg(ctx, rgb):
    ctx.set_source_rgb(*rgb)
    ctx.paint()


def invert(ctx):
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_DIFFERENCE)
    ctx.set_source_rgb(1, 1, 1)
    ctx.paint()
    ctx.restore()


# ================================================================== SCENE 0: intro
def scene0(ctx, lt):
    fill_bg(ctx, BG)
    # dot -> line
    r = 9 * spring(prog(lt, 0.0, 0.5), 2.2, 5)
    hl = oexpo(prog(lt, 0.33, 0.85)) * W * 0.40
    gap = oexpo(prog(lt, 0.82, 1.35)) * 118
    thick = max(2.4, r * 2 * (1 - prog(lt, 0.33, 0.5)))
    ctx.set_source_rgb(*FG)
    if lt < 0.82:
        rrect(ctx, CX - hl - r, CY - thick / 2, 2 * (hl + r), thick, thick / 2)
        ctx.fill()
    else:
        for sgn in (-1, 1):
            rrect(ctx, CX - hl - r, CY + sgn * gap - 1.2, 2 * (hl + r), 2.4, 1.2)
            ctx.fill()
        # word between the lines
        ctx.save()
        ctx.rectangle(0, CY - gap + 2, W, 2 * gap - 4)
        ctx.clip()
        tr = lerp(140, 34, oexpo(prog(lt, 0.82, 1.7)))
        lay, w = layout(ctx, "SHOWREEL", 150, F_XLIGHT, tr)
        x0 = CX - w / 2
        for i, (ch, ox, adv) in enumerate(lay):
            u = oexpo(prog(lt, 0.86 + i * 0.035, 1.35 + i * 0.035))
            yoff = (1 - u) * 190 * (1 if i % 2 else -1)
            ctx.move_to(x0 + ox, CY + CAP * 150 / 2 + yoff)
            ctx.set_source_rgb(*FG)
            ctx.show_text(ch)
        ctx.restore()
        # small label ticks on lines
        a = prog(lt, 1.05, 1.3)
        text(ctx, "CLAUDE", CX - hl - r, CY - gap - 16, 15, F_MONO, 0, 3, GREY, a)
        text(ctx, "MOTION DESIGN", CX + hl + r, CY + gap + 32, 15, F_MONO, 1, 3, GREY, a)
    # iris into scene 1 (difference -> word inverts inside)
    u = prog(lt, 1.45, 1.875)
    if u > 0:
        rad = (u ** 3) * math.hypot(CX, CY) * 1.02
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_DIFFERENCE)
        ctx.set_source_rgb(1, 1, 1)
        ctx.arc(CX, CY, rad, 0, TAU)
        ctx.fill()
        ctx.restore()


# ================================================================== SCENE 1: kinetic type
def scene1(ctx, lt):
    i = min(3, int(lt / BEAT))
    bl = lt - i * BEAT
    ink = BG
    paper = FG
    if i == 2:
        ink, paper = FG, BG
    fill_bg(ctx, paper)
    size = 300
    base = CY + CAP * size / 2
    if i == 0:  # letters drop with overshoot
        lay, w = layout(ctx, "DESIGN", size, F_BLACK, -6)
        x0 = CX - w / 2
        for k, (ch, ox, adv) in enumerate(lay):
            u = cl((bl - k * 0.028) / 0.32)
            y = base - (1 - oback(u, 2.4)) * 700 if u < 1 else base
            ctx.save()
            ctx.translate(x0 + ox + adv / 2, y)
            ctx.rotate((1 - oexpo(u)) * (0.5 if k % 2 else -0.5))
            ctx.move_to(-adv / 2, 0)
            ctx.set_source_rgb(*ink)
            ctx.show_text(ch)
            ctx.restore()
        # caption
        text(ctx, "01  TYPE THAT LANDS ON THE BEAT", CX, base + 90, 20, F_MONO, 0.5, 4, ink, prog(bl, 0.15, 0.3))
    elif i == 1:  # bar-wipe reveal with stretch
        lay, w = layout(ctx, "MOTION", size, F_BLACK, -6)
        u = oexpo(prog(bl, 0.0, 0.42))
        sx = lerp(1.9, 1.0, u)
        edge = lerp(CX - w * sx / 2 - 60, CX + w / 2 + 60, ioexpo(prog(bl, 0, 0.3)))
        ctx.save()
        ctx.rectangle(0, 0, edge, H)
        ctx.clip()
        ctx.translate(CX, base)
        ctx.scale(sx, 1)
        ctx.set_source_rgb(*ink)
        for ch, ox, _ in lay:
            ctx.move_to(-w / 2 + ox, 0)
            ctx.show_text(ch)
        ctx.restore()
        bw = 40 * (1 - prog(bl, 0.25, 0.4))
        if bw > 0:
            ctx.set_source_rgb(*ink)
            ctx.rectangle(edge, CY - 220, bw, 440)
            ctx.fill()
        # speed lines
        for k in range(7):
            y = CY - 260 + k * 86
            lx = edge - 400 - hsh(k) * 600
            ctx.set_source_rgba(*ink, 0.25 * (1 - prog(bl, 0.2, 0.4)))
            ctx.rectangle(lx, y, 300 + hsh(k + 9) * 300, 3)
            ctx.fill()
    elif i == 2:  # scale slam w/ rotation
        u = oexpo(prog(bl, 0.0, 0.4))
        sc = lerp(7.0, 1.0, u)
        ctx.save()
        ctx.translate(CX, CY)
        ctx.rotate(lerp(-0.35, 0.0, u))
        ctx.scale(sc, sc)
        lay, w = layout(ctx, "RHYTHM", size, F_BLACK, -6)
        ctx.set_source_rgb(*ink)
        for ch, ox, _ in lay:
            ctx.move_to(-w / 2 + ox, CAP * size / 2)
            ctx.show_text(ch)
        ctx.restore()
        # thin rotating rings punch
        for k in range(3):
            rr = 300 + oexpo(prog(bl, k * 0.04, 0.45)) * (500 + k * 160)
            ctx.set_source_rgba(*ink, 0.5 * (1 - prog(bl, 0.1, 0.46)))
            ctx.set_line_width(2)
            ctx.arc(CX, CY, rr, 0, TAU)
            ctx.stroke()
    else:  # echo stack
        lay, w = layout(ctx, "CODE", size, F_BLACK, -4)
        spread = oexpo(prog(bl, 0.0, 0.38))
        for k in range(-5, 6):
            if k == 0:
                continue
            dy = k * 150 * spread
            ctx.save()
            ctx.translate(CX, base + dy)
            for ch, ox, _ in lay:
                ctx.move_to(-w / 2 + ox, 0)
                ctx.text_path(ch)
            ctx.set_source_rgba(*ink, 1 - abs(k) / 6.5)
            ctx.set_line_width(2)
            ctx.stroke()
            ctx.restore()
        ctx.save()
        ctx.translate(CX, base)
        ctx.set_source_rgb(*ink)
        for ch, ox, _ in lay:
            ctx.move_to(-w / 2 + ox, 0)
            ctx.show_text(ch)
        ctx.restore()
        # bar wipe to black (scene 2)
        n = 16
        for k in range(n):
            u = ioexpo(prog(bl, 0.2 + k * 0.012, 0.42 + k * 0.012))
            if u > 0:
                ctx.set_source_rgb(*BG)
                ctx.rectangle(k * W / n - 1, 0, W / n + 2, H * u)
                ctx.fill()


# ================================================================== SCENE 2: procedural grid
GCOLS, GROWS, CELL = 33, 19, 60


def scene2(ctx, lt):
    fill_bg(ctx, BG)
    ctx.save()
    zoom = lerp(1.18, 1.0, oexpo(prog(lt, 0, 1.2))) * (1 + 2.6 * iexpo(prog(lt, 1.55, 1.875)))
    ctx.translate(CX, CY)
    ctx.rotate(lerp(-0.08, 0.06, iocubic(prog(lt, 0, 1.875))))
    ctx.scale(zoom, zoom)
    ox = -(GCOLS - 1) * CELL / 2
    oy = -(GROWS - 1) * CELL / 2
    beats = [k * BEAT for k in range(4)]
    org = [(0, 0), (-500, -200), (520, 220), (0, 0)]
    ctx.set_source_rgb(*FG)
    end = prog(lt, 1.55, 1.875)
    for gy in range(GROWS):
        for gx in range(GCOLS):
            x = ox + gx * CELL
            y = oy + gy * CELL
            d0 = math.hypot(x, y)
            appear = cl((lt * 2600 - d0) / 300)
            if appear <= 0:
                continue
            wave = 0.5 + 0.5 * math.sin(d0 * 0.016 - lt * 8)
            pulse = 0.0
            for b, (px, py) in zip(beats, org):
                if lt >= b:
                    d = math.hypot(x - px, y - py)
                    ring = (lt - b) * 2300
                    pulse = max(pulse, math.exp(-((d - ring) / 110) ** 2) * math.exp(-(lt - b) * 1.6))
            sz = CELL * (0.12 + 0.30 * wave * 0.6 + 0.62 * pulse)
            sz = lerp(sz, CELL * 1.02, end)
            sz *= oexpo(appear)
            m = 0.5 + 0.5 * math.sin(lt * 3.2 + x * 0.004 - y * 0.003)
            m = max(m, end)
            rot = (1 - m) * wave * math.pi / 2
            ctx.save()
            ctx.translate(x, y)
            ctx.rotate(rot)
            rrect(ctx, -sz / 2, -sz / 2, sz, sz, sz / 2 * (1 - m) if end < 0.5 else 0)
            ctx.restore()
    ctx.fill()
    ctx.restore()


# ================================================================== SCENE 3: 3D points
NP = 1500
_i = np.arange(NP)
_gy = 1 - 2 * (_i + 0.5) / NP
_gr = np.sqrt(1 - _gy ** 2)
_ph = _i * math.pi * (3 - math.sqrt(5))
SPHERE = np.stack([np.cos(_ph) * _gr, _gy, np.sin(_ph) * _gr], 1) * 330
_u = TAU * _i / NP
_v = TAU * (_i * 31 / NP)
TORUS = np.stack([(300 + 110 * np.cos(_v)) * np.cos(_u), 110 * np.sin(_v), (300 + 110 * np.cos(_v)) * np.sin(_u)], 1)
CUBE = SPHERE / np.abs(SPHERE).max(1, keepdims=True) * 0.82
RNDV = np.random.default_rng(3).random(NP)


def shape3(lt):
    a = ioexpo(prog(lt, 0.42, 0.85))
    b = ioexpo(prog(lt, 0.92, 1.30))
    c = ioexpo(prog(lt, 1.36, 1.62))
    P = SPHERE * (1 - a) + TORUS * a
    P = P * (1 - b) + CUBE * b
    P = P * (1 - c) + SPHERE * c
    return P


def proj3(lt):
    P = shape3(lt)
    ay = lt * 1.35 + 0.4
    ax = 0.45 + math.sin(lt * 1.1) * 0.35
    pulse = 1 + 0.10 * kick_env(S[3] + lt)
    grow = oexpo(prog(lt, 0.0, 0.45))
    explode = iexpo(prog(lt, 1.55, 1.875)) * (1.5 + 2.0 * RNDV)
    sc = pulse * grow * (1 + explode)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    x1 = x * math.cos(ay) + z * math.sin(ay)
    z1 = -x * math.sin(ay) + z * math.cos(ay)
    y2 = y * math.cos(ax) - z1 * math.sin(ax)
    z2 = y * math.sin(ax) + z1 * math.cos(ax)
    x1, y2, z2 = x1 * sc, y2 * sc, z2 * sc
    f = 1300
    s = f / (f + z2 + 200)
    return CX + x1 * s, CY + y2 * s, z2, s


def scene3(ctx, lt):
    fill_bg(ctx, BG)
    X, Y, Z, s = proj3(lt)
    # orbit rings
    ay = lt * 0.9
    for k, (rad, tilt) in enumerate([(470, 1.2), (540, 0.4), (610, -0.7)]):
        pts = []
        for j in range(121):
            a = TAU * j / 120
            x, y, z = math.cos(a) * rad, 0, math.sin(a) * rad
            y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
            x, z = x * math.cos(ay + k) + z * math.sin(ay + k), -x * math.sin(ay + k) + z * math.cos(ay + k)
            ss = 1300 / (1300 + z + 200)
            pts.append((CX + x * ss, CY + y * ss))
        u = oexpo(prog(lt, 0.1 + k * 0.08, 0.9 + k * 0.08))
        nseg = int(120 * u)
        if nseg > 1:
            ctx.move_to(*pts[0])
            for p in pts[1:nseg + 1]:
                ctx.line_to(*p)
            ctx.set_source_rgba(*GREY, 0.45 * (1 - prog(lt, 1.5, 1.8)))
            ctx.set_line_width(1.3)
            ctx.stroke()
    # spiral polyline through points
    ctx.move_to(X[0], Y[0])
    for k in range(1, NP):
        ctx.line_to(X[k], Y[k])
    ctx.set_source_rgba(*FG, 0.13 * (1 - prog(lt, 1.5, 1.7)))
    ctx.set_line_width(1)
    ctx.stroke()
    # dots, far to near
    order = np.argsort(-Z)
    dn = (Z - Z.min()) / (np.ptp(Z) + 1e-6)
    for k in order:
        b = 0.25 + 0.75 * (1 - dn[k])
        r = 1.2 + 3.4 * (1 - dn[k]) * s[k]
        ctx.set_source_rgb(b * FG[0], b * FG[1], b * FG[2])
        ctx.arc(X[k], Y[k], r, 0, TAU)
        ctx.fill()
    # label
    lab = ["SPHERE", "TORUS", "CUBE", "SPHERE"][min(3, int(lt / BEAT))]
    text(ctx, lab, CX, CY + 470, 18, F_MONO, 0.5, 8, GREY, prog(lt, 0.2, 0.4) * (1 - prog(lt, 1.5, 1.6)))
    # flash in
    fl = math.exp(-lt * 12)
    if fl > 0.01:
        ctx.set_source_rgba(1, 1, 1, fl)
        ctx.paint()


# ================================================================== SCENE 4: particles -> word
def _text_targets(word, size, n):
    surf = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
    c = cairo.Context(surf)
    lay, w = layout(c, word, size, F_BLACK, -4)
    c.set_source_rgba(1, 1, 1, 1)
    for ch, ox, _ in lay:
        c.move_to(CX - w / 2 + ox, CY + CAP * size / 2)
        c.show_text(ch)
    surf.flush()
    st = surf.get_stride()
    a = np.ndarray((H, st), np.uint8, surf.get_data())[:, :W]
    ys, xs = np.nonzero(a[::5, ::5] > 128)
    ys, xs = ys * 5.0, xs * 5.0
    sel = np.random.default_rng(11).choice(len(xs), n, replace=len(xs) < n)
    return xs[sel], ys[sel]


TX, TY = _text_targets("MOTION", 340, NP)
# assign targets by angle so particles travel coherently
_X0, _Y0, _, _ = proj3(S[4] - S[3])
_X0m, _Y0m, _, _ = proj3(S[4] - S[3] - 1 / 60)
_ord_src = np.argsort(np.arctan2(_Y0 - CY, _X0 - CX))
_ord_dst = np.argsort(np.arctan2(TY - CY, TX - CX))
_perm = np.empty(NP, int)
_perm[_ord_src] = _ord_dst
TX, TY = TX[_perm], TY[_perm]
V0X = np.clip((_X0 - _X0m) * 60, -9000, 9000) * 0.25
V0Y = np.clip((_Y0 - _Y0m) * 60, -9000, 9000) * 0.25
STAG = 0.28 + 0.38 * np.random.default_rng(5).random(NP)


def parts(lt):
    k = 2.6
    drift = (1 - np.exp(-lt * k)) / k
    px = _X0 + V0X * drift
    py = _Y0 + V0Y * drift
    # swirl around centre
    dx, dy = px - CX, py - CY
    ang = 0.9 * drift * 2 * np.exp(-np.hypot(dx, dy) / 900)
    ca, sa = np.cos(ang), np.sin(ang)
    px, py = CX + dx * ca - dy * sa, CY + dx * sa + dy * ca
    u = np.clip((lt - STAG) / 0.62, 0, 1)
    e = 1 - (1 - u) ** 4
    # arc offset perpendicular to travel
    ddx, ddy = TX - px, TY - py
    arc = np.sin(np.pi * e) * 0.25
    qx = px + ddx * e - ddy * arc
    qy = py + ddy * e + ddx * arc
    jit = 1.5 * (1 - prog(lt, 1.3, 1.5))
    qx += np.sin(lt * 9 + np.arange(NP)) * jit * e
    qy += np.cos(lt * 7 + np.arange(NP) * 1.3) * jit * e
    # end: scatter out
    sc = iexpo(prog(lt, 1.62, 1.875))
    qx = qx + (qx - CX) * sc * 1.6
    qy = qy + (qy - CY) * sc * 1.6 + sc * 300 * RNDV
    return qx, qy


def scene4(ctx, lt):
    fill_bg(ctx, BG)
    X, Y = parts(lt)
    Xp, Yp = parts(max(0.0, lt - 1 / 60))
    solid = oexpo(prog(lt, 1.38, 1.55)) * (1 - prog(lt, 1.62, 1.7))
    if solid > 0:
        lay, w = layout(ctx, "MOTION", 340, F_BLACK, -4)
        ctx.set_source_rgba(*FG, solid)
        for ch, ox, _ in lay:
            ctx.move_to(CX - w / 2 + ox, CY + CAP * 340 / 2)
            ctx.show_text(ch)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(3.2)
    ctx.set_source_rgba(*FG, 0.95)
    for k in range(NP):
        ctx.move_to(Xp[k], Yp[k])
        ctx.line_to(X[k] + 0.01, Y[k])
    ctx.stroke()
    text(ctx, "1500 PARTICLES  /  ONE WORD", CX, CY + 300, 18, F_MONO, 0.5, 6, GREY,
         prog(lt, 1.0, 1.2) * (1 - prog(lt, 1.6, 1.7)))
    # diagonal wipe to white
    u = ioexpo(prog(lt, 1.58, 1.875))
    if u > 0:
        ctx.save()
        ctx.translate(CX, CY)
        ctx.rotate(-0.35)
        ctx.set_source_rgb(*FG)
        ctx.rectangle(-1500, -900, 3000 * u, 1800)
        ctx.fill()
        ctx.restore()


# ================================================================== SCENE 5: shape morph
NTH = 360
TH = np.linspace(0, TAU, NTH, endpoint=False)


def poly_r(n):
    seg = TAU / n
    return math.cos(math.pi / n) / np.cos((TH % seg) - math.pi / n)


R_CIRC = np.ones(NTH)
R_SQ = poly_r(4) * 1.08
R_TRI = poly_r(3) * 1.25
_tri = np.abs(((TH * 5 / TAU) % 1) * 2 - 1)
R_STAR = 0.42 + 0.68 * _tri ** 1.6
SHAPES = [R_CIRC, R_SQ, R_TRI, R_STAR]
NAMES = ["CIRCLE", "SQUARE", "TRIANGLE", "STAR"]


def shape5(lt):
    r = R_CIRC.copy()
    rot = 0.0
    for k in range(1, 4):
        m = spring(prog(lt, k * BEAT - 0.02, k * BEAT + 0.55), 2.4, 5.5)
        r = r + (SHAPES[k] - SHAPES[k - 1]) * m
        rot += m * (math.pi / 2 if k != 3 else math.pi / 5 + 0.3)
    sc = 240 * spring(prog(lt, 0.0, 0.6), 2.0, 5) * (1 + 0.07 * kick_env(S[5] + lt))
    sc *= 1 - iexpo(prog(lt, 1.6, 1.86))
    rot += -math.pi / 2 + lt * 0.4
    return r * sc, rot


def draw_shape(ctx, r, rot, cx=CX, cy=CY):
    a = TH + rot
    xs = cx + np.cos(a) * r
    ys = cy + np.sin(a) * r
    ctx.move_to(xs[0], ys[0])
    for k in range(1, NTH):
        ctx.line_to(xs[k], ys[k])
    ctx.close_path()


def scene5(ctx, lt, t_abs=None):
    fill_bg(ctx, FG)
    ink = BG
    # dashed orbit + satellites
    ctx.save()
    ctx.set_dash([4, 10], lt * 40)
    ctx.set_line_width(1.5)
    ctx.set_source_rgba(*ink, 0.35)
    ctx.arc(CX, CY, 420, 0, TAU)
    ctx.stroke()
    ctx.restore()
    for k in range(3):
        a = lt * (1.4 + k * 0.5) + k * 2.1
        rad = 420
        ctx.set_source_rgb(*ink)
        ctx.arc(CX + math.cos(a) * rad, CY + math.sin(a) * rad, 7 - k * 1.5, 0, TAU)
        ctx.fill()
    # echoes
    for e in range(14, 0, -1):
        r, rot = shape5(max(0.0, lt - e * 0.028))
        draw_shape(ctx, r * (1 + e * 0.075), rot - e * 0.03)
        ctx.set_source_rgba(*ink, (1 - e / 15) * 0.45)
        ctx.set_line_width(1.6)
        ctx.stroke()
    r, rot = shape5(lt)
    draw_shape(ctx, r, rot)
    ctx.set_source_rgb(*ink)
    ctx.fill()
    i = min(3, int(lt / BEAT))
    text(ctx, NAMES[i], CX, CY + 520 - 40, 18, F_MONO, 0.5, 8, ink, 0.8 * (1 - prog(lt, 1.6, 1.7)))
    # audio-reactive bars
    t = S[5] + lt
    ke = kick_env(t, 6)
    nb = 56
    bw = 1240 / nb
    for k in range(nb):
        x = CX - 620 + k * bw
        hh = 6 + 90 * ke * (0.45 + 0.55 * abs(math.sin(k * 0.61 + t * 13))) * math.exp(-((k - nb / 2) / (nb / 3)) ** 2)
        hh += 10 * abs(math.sin(k * 1.7 + t * 31))
        ctx.set_source_rgba(*ink, 0.85)
        ctx.rectangle(x, H - 150 - hh, bw - 4, hh)
        ctx.fill()


# ================================================================== SCENE 6: montage
def tunnel(ctx, lt, inv=False):
    fill_bg(ctx, BG)
    ctx.set_source_rgb(*FG)
    for k in range(24):
        z = (k - lt * 14) % 24 + 0.3
        sz = 1400 / z
        ctx.save()
        ctx.translate(CX, CY)
        ctx.rotate(z * 0.12 + lt)
        ctx.set_line_width(max(1, 12 / z))
        rrect(ctx, -sz, -sz * 0.62, 2 * sz, 1.24 * sz, sz * 0.15)
        ctx.restore()
        ctx.stroke()


def bignum(ctx, lt, fi):
    fill_bg(ctx, FG)
    s = "%03d" % (fi % 1000)
    lay, w = layout(ctx, s, 640, F_BLACK, -20)
    ctx.set_source_rgb(*BG)
    for ch, ox, _ in lay:
        ctx.move_to(CX - w / 2 + ox, CY + CAP * 640 / 2)
        ctx.show_text(ch)
    text(ctx, "FRAME", 120, 160, 22, F_MONO, 0, 6, BG)


def scene6(ctx, lt, fi):
    c = min(7, int(lt / (BEAT / 2)))
    cl_ = lt - c * BEAT / 2
    glitch = cl_ < 3 / 60
    if c == 0:
        scene2(ctx, 0.75 + cl_)
        invert(ctx)
    elif c == 1:
        bignum(ctx, cl_, fi)
    elif c == 2:
        ctx.save()
        ctx.translate(CX, CY)
        ctx.scale(1.7, 1.7)
        ctx.translate(-CX, -CY)
        scene3(ctx, 0.7 + cl_ * 1.4)
        ctx.restore()
    elif c == 3:
        scene1(ctx, 2 * BEAT + 0.05 + cl_ * 0.6)
        invert(ctx)
    elif c == 4:
        scene5(ctx, 3 * BEAT + 0.2 + cl_)
        if int(cl_ / (BEAT / 4)) % 2:
            invert(ctx)
    elif c == 5:
        scene4(ctx, 1.45 + cl_ * 0.3)
        if int(cl_ / (BEAT / 4)) % 2:
            invert(ctx)
    elif c == 6:
        tunnel(ctx, cl_ + 0.2)
        if int(cl_ / (BEAT / 8)) % 2:
            invert(ctx)
    else:
        # suck-in before the drop
        fill_bg(ctx, BG)
        u = prog(cl_, 0, BEAT / 2)
        for k in range(6):
            rr = (1 - iexpo(cl_ / (BEAT / 2))) * (200 + k * 160) * (1 - u) + 4
            ctx.set_source_rgba(*FG, 0.2 + 0.1 * k)
            ctx.set_line_width(2)
            ctx.arc(CX, CY, max(1, rr), 0, TAU)
            ctx.stroke()
        ctx.set_source_rgb(*FG)
        ctx.arc(CX, CY, 4 + 10 * u, 0, TAU)
        ctx.fill()
        glitch = False
    return glitch


# ================================================================== SCENE 7: outro
def scene7(ctx, lt):
    fill_bg(ctx, BG)
    col = iexpo(prog(lt, 1.32, 1.62))
    ctx.save()
    ctx.translate(CX, CY)
    ctx.rotate(col * 0.4)
    ctx.scale(max(1e-3, 1 - col), max(1e-3, 1 - col))
    ctx.translate(-CX, -CY)
    # shockwaves
    for k in range(4):
        u = oexpo(prog(lt, k * 0.07, 1.3 + k * 0.07))
        if 0 < u < 1:
            ctx.set_source_rgba(*FG, 0.35 * (1 - u))
            ctx.set_line_width(2)
            ctx.arc(CX, CY - 30, 60 + u * 1300, 0, TAU)
            ctx.stroke()
    size = 230
    base = CY + 10
    lay, w = layout(ctx, "CLAUDE", size, F_BLACK, -4)
    x0 = CX - w / 2
    ctx.save()
    ctx.rectangle(0, base - size, W, size + 18)
    ctx.clip()
    for k, (ch, ox, adv) in enumerate(lay):
        u = oexpo(prog(lt, 0.04 + k * 0.045, 0.62 + k * 0.045))
        ctx.move_to(x0 + ox, base + (1 - u) * size * 1.1)
        ctx.set_source_rgb(*FG)
        ctx.show_text(ch)
    ctx.restore()
    lw = oexpo(prog(lt, 0.3, 0.9)) * w
    ctx.set_source_rgb(*FG)
    ctx.rectangle(CX - lw / 2, base + 46, lw, 3)
    ctx.fill()
    sub = "MOTION DESIGN   ·   SHOWREEL 2026"
    lay, sw = layout(ctx, sub, 32, F_LIGHT, 10)
    for k, (ch, ox, _) in enumerate(lay):
        a = prog(lt, 0.45 + k * 0.012, 0.6 + k * 0.012)
        ctx.move_to(CX - sw / 2 + ox, base + 118 + (1 - a) * 14)
        ctx.set_source_rgba(*FG, a)
        ctx.show_text(ch)
    text(ctx, "every frame and every note made in code", CX, base + 178, 17, F_MONO, 0.5, 3, GREY,
         prog(lt, 0.8, 1.0))
    ctx.restore()
    # final dot
    if lt > 1.5:
        d = spring(prog(lt, 1.55, 1.8), 2, 5)
        fade = 1 - prog(lt, 1.72, 1.875)
        ctx.set_source_rgba(*FG, fade)
        ctx.arc(CX, CY, 9 * d, 0, TAU)
        ctx.fill()
    fl = math.exp(-lt * 9)
    ctx.set_source_rgba(1, 1, 1, fl)
    ctx.paint()


# ================================================================== HUD
TITLES = ["INTRO", "KINETIC TYPE", "PROCEDURAL GRID", "3D POINT CLOUD", "PARTICLES", "SHAPE MORPH", "MONTAGE", "END"]


def hud(ctx, t, fi):
    a = prog(t, 0.25, 0.7) * (1 - prog(t, 14.1, 14.4))
    if a <= 0:
        return
    sc = min(7, int(t / S[1]))
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_DIFFERENCE)
    c = (0.85 * a,) * 3
    m = 64
    ctx.set_source_rgb(*c)
    ctx.set_line_width(2)
    L = 22 * a
    for x, y, sx, sy in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        ctx.move_to(x, y + sy * L)
        ctx.line_to(x, y)
        ctx.line_to(x + sx * L, y)
    ctx.stroke()
    ff = fi % 60
    ss = int(t)
    text(ctx, "CLAUDE  /  MOTION REEL", m + 34, m + 18, 14, F_MONO, 0, 3, c)
    text(ctx, "%02d / 08   %s" % (sc + 1, TITLES[sc]), W - m - 34, m + 18, 14, F_MONO, 1, 3, c)
    text(ctx, "00:00:%02d:%02d" % (ss, ff), m + 34, H - m - 6, 14, F_MONO, 0, 3, c)
    text(ctx, "1920×1080  ·  60 FPS  ·  128 BPM", W - m - 34, H - m - 6, 14, F_MONO, 1, 3, c)
    # progress
    x0, x1, y = 420, W - 470, H - m - 11
    ctx.rectangle(x0, y, (x1 - x0) * t / DUR, 1.5)
    ctx.fill()
    for k in range(1, 8):
        xx = x0 + (x1 - x0) * S[k] / DUR
        ctx.rectangle(xx, y - 5, 1.5, 11)
        ctx.fill()
    ctx.restore()


# ================================================================== frame
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.16 * (((XX - CX) / CX) ** 2 + ((YY - CY) / CY) ** 2) ** 1.6).clip(0.78, 1)[..., None]
del YY, XX


def draw(ctx, t, fi):
    sc = min(7, int(t / S[1] + 1e-9))
    lt = t - S[sc]
    ke = kick_env(t, 12)
    ctx.save()
    if 1 <= sc <= 6:
        ctx.translate(math.sin(t * 91) * 5 * ke, math.cos(t * 77) * 5 * ke)
    glitch = False
    if sc == 0:
        scene0(ctx, lt)
    elif sc == 1:
        scene1(ctx, lt)
    elif sc == 2:
        scene2(ctx, lt)
    elif sc == 3:
        scene3(ctx, lt)
    elif sc == 4:
        scene4(ctx, lt)
    elif sc == 5:
        scene5(ctx, lt)
    elif sc == 6:
        glitch = scene6(ctx, lt, fi)
    else:
        scene7(ctx, lt)
    ctx.restore()
    hud(ctx, t, fi)
    return glitch


def render(fi):
    t = fi / FPS
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    glitch = draw(ctx, t, fi)
    surf.flush()
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    rng = np.random.default_rng(fi)
    if glitch:
        for _ in range(9):
            y0 = int(rng.integers(0, H - 40))
            hh = int(rng.integers(8, 90))
            a[y0:y0 + hh] = np.roll(a[y0:y0 + hh], int(rng.integers(-160, 160)), axis=1)
    f = a[..., :3].astype(np.float32) * VIG
    f += rng.normal(0, 7.0, (H, W, 1)).astype(np.float32)
    a[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
    return a.tobytes()


if __name__ == "__main__":
    import subprocess
    from multiprocessing import Pool
    out = sys.argv[1]
    frames = range(int(DUR * FPS))
    if len(sys.argv) > 2:  # stills for checking: render.py dir f1 f2 ...
        import os
        os.makedirs(out, exist_ok=True)
        for f in map(int, sys.argv[2:]):
            surf_bytes = render(f)
            arr = np.frombuffer(surf_bytes, np.uint8).reshape(H, W, 4)[..., 2::-1]
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-i", "-", f"{out}/f{f:03d}.png"], input=np.ascontiguousarray(arr).tobytes())
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "15",
                          "-pix_fmt", "yuv420p", "-tune", "grain", out], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, b in enumerate(pool.imap(render, frames, chunksize=4)):
            p.stdin.write(b)
            if k % 60 == 0:
                print("frame", k, flush=True)
    p.stdin.close()
    p.wait()
