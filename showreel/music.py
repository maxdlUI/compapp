"""Synthesized soundtrack, 128 BPM, A minor, exactly 15 s. No samples."""
import numpy as np
from numba import njit
import wave

SR = 48000
BPM = 128.0
BEAT = 60.0 / BPM
DUR = 15.0
N = int(SR * DUR)
rng = np.random.default_rng(7)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12.0)


@njit(cache=True)
def svf(x, cutoff, res, mode):
    """TPT state-variable filter with per-sample cutoff. mode 0 LP, 1 BP, 2 HP."""
    y = np.zeros_like(x)
    ic1 = 0.0
    ic2 = 0.0
    k = 2.0 - 2.0 * res
    for i in range(x.shape[0]):
        c = cutoff[i]
        if c > 20000.0:
            c = 20000.0
        if c < 20.0:
            c = 20.0
        g = np.tan(np.pi * c / 48000.0)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode == 0:
            y[i] = v2
        elif mode == 1:
            y[i] = v1
        else:
            y[i] = x[i] - k * v1 - v2
    return y


def polyblep_saw(freq, n, phase0=0.0):
    dt = freq / SR
    if np.isscalar(dt):
        dt = np.full(n, dt)
    ph = (phase0 + np.cumsum(dt)) % 1.0
    s = 2 * ph - 1
    m = ph < dt
    t = ph[m] / dt[m]
    s[m] -= t + t - t * t - 1
    m = ph > 1 - dt
    t = (ph[m] - 1) / dt[m]
    s[m] -= t * t + t + t + 1
    return s


def env_adsr(n, a, d, s, r, gate):
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    rel = t > gate
    e[rel] = e[rel] * np.exp(-(t[rel] - gate) / max(r, 1e-6))
    return e


L = np.zeros(N)
R = np.zeros(N)
bus_rev_L = np.zeros(N)
bus_rev_R = np.zeros(N)


def add(sig, t0, gain=1.0, pan=0.0, rev=0.0):
    i0 = int(round(t0 * SR))
    if i0 >= N:
        return
    sig = sig[: N - i0]
    gl = gain * np.cos((pan + 1) * np.pi / 4) * np.sqrt(2)
    gr = gain * np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
    L[i0:i0 + len(sig)] += sig * gl
    R[i0:i0 + len(sig)] += sig * gr
    if rev:
        bus_rev_L[i0:i0 + len(sig)] += sig * gl * rev
        bus_rev_R[i0:i0 + len(sig)] += sig * gr * rev


def b2t(b):
    return b * BEAT


# ---------------------------------------------------------------- instruments
def kick(punch=1.0):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 46 + 190 * np.exp(-t * 32) + 60 * np.exp(-t * 200)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 7.5)
    click = svf(rng.standard_normal(n) * np.exp(-t * 400), np.full(n, 5000.0), 0.2, 1)
    s = np.tanh((body * 1.6 + click * 0.4 * punch) * 1.4)
    return s


def clap():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    e = np.zeros(n)
    for k, o in enumerate([0, 0.011, 0.022, 0.034]):
        m = t >= o
        e[m] += np.exp(-(t[m] - o) * (180 if k < 3 else 16)) * (0.8 if k < 3 else 1.0)
    s = svf(nz * e, np.full(n, 1500.0), 0.55, 1) * 2.2
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * 0.3
    return s + tone


def hat(open_=False):
    n = int((0.35 if open_ else 0.07) * SR)
    t = np.arange(n) / SR
    # metallic: sum of detuned square-ish partials + noise, highpassed
    ratios = [2, 3, 4.16, 5.43, 6.79, 8.21]
    m = sum(np.sign(np.sin(2 * np.pi * 330 * r * t)) for r in ratios) / 6
    nz = rng.standard_normal(n)
    s = svf(m * 0.5 + nz * 0.7, np.full(n, 8000.0), 0.3, 2)
    return s * np.exp(-t * (9 if open_ else 70))


def snare():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    nz = svf(rng.standard_normal(n), np.full(n, 3500.0), 0.3, 1) * np.exp(-t * 22)
    tone = np.sin(2 * np.pi * (180 + 60 * np.exp(-t * 40)) * t) * np.exp(-t * 25)
    return nz * 1.4 + tone * 0.6


def bass_note(note, dur, cut=900.0):
    n = int(dur * SR)
    f = midi(note)
    s = polyblep_saw(f, n) * 0.6 + polyblep_saw(f * 1.004, n) * 0.4
    sub = np.sin(2 * np.pi * f / 2 * np.arange(n) / SR) * 0.0 + np.sin(2 * np.pi * f * np.arange(n) / SR)
    e = env_adsr(n, 0.003, 0.09, 0.35, 0.02, dur - 0.02)
    fc = 180 + cut * env_adsr(n, 0.001, 0.07, 0.15, 0.02, dur)
    out = svf(s, fc, 0.45, 0) * 1.3 + sub * 0.6
    return np.tanh(out * e * 1.5)


def pluck(note, dur=0.35, bright=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi(note)
    s = polyblep_saw(f, n) * 0.5 + np.sign(np.sin(2 * np.pi * f * 1.002 * t)) * 0.25
    fc = 300 + 5200 * bright * np.exp(-t * 18)
    return svf(s, fc, 0.6, 0) * np.exp(-t * 9)


def bell(note, dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi(note)
    mod = np.sin(2 * np.pi * f * 3.5 * t) * 2.2 * np.exp(-t * 3)
    return np.sin(2 * np.pi * f * t + mod) * np.exp(-t * 2.2)


def pad(notes, dur, att=0.6, rel=0.8, cut0=500.0, cut1=2400.0):
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    sL = np.zeros(n)
    sR = np.zeros(n)
    for nt in notes:
        f = midi(nt)
        for d, p in [(-0.11, -0.8), (0.0, 0.0), (0.12, 0.8), (0.05, -0.3), (-0.06, 0.3)]:
            v = polyblep_saw(f * 2 ** (d / 12), n, rng.random())
            sL += v * (1 - p) * 0.5
            sR += v * (1 + p) * 0.5
    e = env_adsr(n, att, 1.0, 1.0, rel * 0.5, dur)
    fc = cut0 + (cut1 - cut0) * np.clip(t / max(dur, 1e-3), 0, 1) ** 1.5
    return (svf(sL, fc, 0.25, 0) * e / len(notes), svf(sR, fc, 0.25, 0) * e / len(notes))


def whoosh(dur, f0, f1, rise=True):
    n = int(dur * SR)
    x = np.linspace(0, 1, n)
    fc = f0 * (f1 / f0) ** x
    nz = rng.standard_normal(n)
    e = (x ** 2.2) if rise else np.sin(np.pi * x) ** 2
    return svf(nz, fc, 0.75, 1) * e


def impact():
    n = int(3.2 * SR)
    t = np.arange(n) / SR
    f = 32 + 90 * np.exp(-t * 9)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
    nz = svf(rng.standard_normal(n), 900 + 9000 * np.exp(-t * 3), 0.2, 0) * np.exp(-t * 2.5)
    return np.tanh(boom * 1.8) + nz * 0.45


def blip(f, dur=0.08):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 60)


# ---------------------------------------------------------------- arrangement
# beats: 0-4 intro | 4-24 groove (5 bars) | 24-28 build | 28-32 outro
chords = {  # bar -> (root midi, chord tones)
    1: (45, [57, 60, 64, 67, 71]),   # Am9
    2: (41, [57, 60, 65, 69, 72]),   # Fmaj7
    3: (48, [55, 60, 64, 67, 71]),   # Cmaj7
    4: (43, [55, 59, 62, 67, 74]),   # G
    5: (45, [57, 60, 64, 69, 71]),   # Am
    6: (41, [57, 60, 65, 67, 72]),   # F add9 (build)
}

sidechain = np.ones(N)
kick_times = []

# intro
pl, pr = pad([57, 60, 64, 71], b2t(4.2), att=1.2, rel=0.6, cut0=250, cut1=1800)
add(pl, 0, 0.55, -0.4, 0.5)
add(pr, 0, 0.55, 0.4, 0.5)
add(blip(1760), 0.03, 0.25, 0.0, 0.6)
add(blip(2637), b2t(1.0), 0.18, -0.5, 0.6)
add(blip(2349), b2t(1.5), 0.18, 0.5, 0.6)
add(whoosh(b2t(4), 300, 9000), 0, 0.35, 0, 0.3)
riser_n = int(b2t(4) * SR)
tt = np.arange(riser_n) / SR
add(polyblep_saw(110 * 2 ** (tt / b2t(4) * 2), riser_n) * (tt / b2t(4)) ** 3 * 0.18, 0, 1.0, 0, 0.3)
for i in range(8):  # ticking intro arp
    add(pluck([69, 76, 72, 79, 69, 76, 74, 81][i], 0.3, 0.4), b2t(i * 0.5), 0.25 * (0.4 + i / 10), (-1) ** i * 0.5, 0.6)

# groove + build
for bar in range(1, 7):
    root, tones = chords[bar]
    bt = bar * 4
    build = bar == 6
    # pads
    pl, pr = pad(tones[:4], b2t(4), att=0.05, rel=0.3, cut0=900, cut1=2600 if not build else 6000)
    add(pl, b2t(bt), 0.35, -0.5, 0.4)
    add(pr, b2t(bt), 0.35, 0.5, 0.4)
    for beat in range(4):
        b = bt + beat
        if not (build and beat >= 3):
            add(kick(), b2t(b), 0.95)
            kick_times.append(b2t(b))
        if beat in (1, 3) and not build:
            add(clap(), b2t(b), 0.42, 0.0, 0.35)
        # hats
        for s16 in range(4):
            if build and beat >= 3:
                continue
            acc = 1.0 if s16 == 2 else 0.45
            if s16 == 2 and beat == 3 and bar % 2 == 0:
                add(hat(True), b2t(b + 0.5), 0.15, 0.3, 0.2)
            else:
                add(hat(), b2t(b + s16 / 4), 0.15 * acc, 0.35 if s16 % 2 else -0.2, 0.1)
        # bass: rolling offbeat 16ths
        for s16 in range(4):
            if build and beat >= 3:
                continue
            if s16 == 0:
                continue
            nt = root + (12 if s16 == 3 else 0)
            add(bass_note(nt, b2t(0.25) * 0.92, 1400 if build else 900), b2t(b + s16 / 4), 0.42)
    # arp 16ths
    seq = [0, 2, 1, 3, 4, 3, 1, 2]
    for s in range(16):
        if build and s >= 12:
            continue
        nt = tones[seq[s % 8]] + (12 if (s // 8) == 1 and bar % 2 else 0)
        add(pluck(nt, 0.28, 0.5 + 0.5 * (s % 4 == 0)), b2t(bt + s / 4), 0.16, (-0.6 if s % 2 else 0.6), 0.45)
        # delay echo
        add(pluck(nt, 0.28, 0.3), b2t(bt + s / 4 + 0.75), 0.05, (0.6 if s % 2 else -0.6), 0.5)

# build: snare roll 8ths -> 16ths -> 32nds over beats 24..27.5
pos = 24.0
while pos < 27.5:
    step = 0.5 if pos < 25 else (0.25 if pos < 26.5 else 0.125)
    lvl = 0.25 + 0.55 * (pos - 24) / 3.5
    add(snare(), b2t(pos), lvl * 0.6, 0.0, 0.35)
    pos += step
add(whoosh(b2t(3.5), 400, 14000), b2t(24), 0.55, 0, 0.3)
rn = int(b2t(3.5) * SR)
tt = np.arange(rn) / SR
add(polyblep_saw(220 * 2 ** (tt / b2t(3.5) * 1.5), rn) * (tt / b2t(3.5)) ** 2 * 0.12, b2t(24), 1.0, 0, 0.3)

# outro
add(impact(), b2t(28), 0.9, 0, 0.5)
add(kick(1.3), b2t(28), 1.0)
kick_times.append(b2t(28))
pl, pr = pad([45, 57, 64, 71, 76], b2t(4.5), att=0.02, rel=1.0, cut0=3000, cut1=500)
add(pl, b2t(28), 0.5, -0.5, 0.6)
add(pr, b2t(28), 0.5, 0.5, 0.6)
add(bell(81, 3.0), b2t(28), 0.22, 0.2, 0.8)
add(bell(88, 2.5), b2t(29), 0.12, -0.4, 0.8)
add(bell(84, 2.5), b2t(29.5), 0.10, 0.4, 0.8)
add(bell(76, 2.5), b2t(30), 0.12, 0.0, 0.8)
add(blip(3520, 0.12), b2t(30.75), 0.12, 0, 0.9)
add(whoosh(1.4, 6000, 300, rise=False), b2t(29.9), 0.18, 0, 0.4)

# transition whooshes at scene boundaries
for b in (8, 12, 16, 20):
    add(whoosh(b2t(1), 500, 8000), b2t(b - 1), 0.12, 0, 0.3)

# ---------------------------------------------------------------- sidechain pads/arp via ducking whole mix except kick is crude;
# instead duck the reverb bus + apply gentle global pump by kicks
pump = np.ones(N)
t_all = np.arange(N) / SR
for kt in kick_times:
    i0 = int(kt * SR)
    seg = t_all[i0:] - kt
    seg = seg[: int(0.4 * SR)]
    pump[i0:i0 + len(seg)] = np.minimum(pump[i0:i0 + len(seg)], 1 - 0.45 * np.exp(-seg * 9))

# reverb: convolution with decaying stereo noise
irn = int(2.2 * SR)
ti = np.arange(irn) / SR
irL = rng.standard_normal(irn) * np.exp(-ti * 2.6)
irR = rng.standard_normal(irn) * np.exp(-ti * 2.6)
irL = svf(irL, 6000 * np.exp(-ti * 1.2) + 800, 0.1, 0)
irR = svf(irR, 6000 * np.exp(-ti * 1.2) + 800, 0.1, 0)
irL /= np.sqrt(np.sum(irL ** 2)) * 4
irR /= np.sqrt(np.sum(irR ** 2)) * 4


def fconv(x, h):
    m = len(x) + len(h)
    nfft = 1 << int(np.ceil(np.log2(m)))
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(h, nfft), nfft)
    return y[: len(x)]


wetL = fconv(bus_rev_L, irL) * pump
wetR = fconv(bus_rev_R, irR) * pump
L = L + wetL * 1.2
R = R + wetR * 1.2

# master: gentle lowpass on very top, soft clip, fade
L = np.tanh(L * 0.9)
R = np.tanh(R * 0.9)
fade = np.clip((DUR - t_all) / 0.6, 0, 1) ** 1.5
L *= fade
R *= fade
peak = max(np.abs(L).max(), np.abs(R).max())
L = L / peak * 0.89
R = R / peak * 0.89

out = np.stack([L, R], 1)
pcm = (out * 32767).astype(np.int16)
import sys
path = sys.argv[1] if len(sys.argv) > 1 else "music.wav"
with wave.open(path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote", path, len(L) / SR, "s, kicks", len(kick_times))
