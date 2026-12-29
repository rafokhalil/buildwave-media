import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1229)

S_L = np.zeros(N); S_R = np.zeros(N)          # sfx (reverb)
M_L = np.zeros(N); M_R = np.zeros(N)          # melodic music (sidechained)
D_L = np.zeros(N); D_R = np.zeros(N)          # drums


def place(sig, t, gain=1.0, pan=0.0, bus="sfx"):
    i = int(round(t * SR))
    if i < 0 or i >= N:
        return
    n = min(len(sig), N - i)
    th = (pan + 1.0) * np.pi / 4.0
    gl, gr = gain * np.cos(th), gain * np.sin(th)
    L, R = {"sfx": (S_L, S_R), "music": (M_L, M_R), "drum": (D_L, D_R)}[bus]
    L[i:i + n] += sig[:n] * gl
    R[i:i + n] += sig[:n] * gr


def lowpass(x, fc, order=2):
    b, a = signal.butter(order, min(fc, SR * 0.45) / (SR / 2), "low")
    return signal.lfilter(b, a, x)


def highpass(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), "high")
    return signal.lfilter(b, a, x)


def bandpass(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(hi, SR * 0.45) / (SR / 2)], "band")
    return signal.lfilter(b, a, x)


def svf_band(x, fc, q=0.8):
    out = np.zeros_like(x)
    low = band = 0.0
    qi = 1.0 / q
    f_arr = 2.0 * np.sin(np.pi * np.minimum(fc, SR * 0.2) / SR)
    for i in range(len(x)):
        f = f_arr[i]
        low += f * band
        high = x[i] - low - qi * band
        band += f * high
        out[i] = band
    return out


# ------------------------------- SFX -------------------------------
def whoosh(dur=0.6, f0=300, f1=3500, q=0.8, peak=0.6):
    n = int(dur * SR)
    y = svf_band(rng.standard_normal(n), np.geomspace(f0, f1, n), q)
    y /= (np.max(np.abs(y)) + 1e-9)
    t = np.linspace(0, 1, n)
    return y * np.sin(np.pi * np.power(t, peak)) ** 2


def swipe(dur=0.16, f0=1800, f1=7000, amp=1.0):
    n = int(dur * SR)
    y = svf_band(rng.standard_normal(n), np.geomspace(f0, f1, n), 1.4)
    y /= (np.max(np.abs(y)) + 1e-9)
    t = np.linspace(0, 1, n)
    return y * np.sin(np.pi * np.power(t, 0.5)) ** 2 * amp


def fm_bell(f, dur=0.7, idx=2.2, ratio=2.0, amp=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * ratio * t) * idx * np.exp(-t / 0.07)
    s = np.sin(2 * np.pi * f * t + mod) * np.exp(-t / 0.20)
    s += 0.25 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / 0.10)
    s *= np.minimum(1, t / 0.003)
    return s * amp * 0.8


def tick(f=2600, dur=0.035, amp=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = np.diff(rng.standard_normal(n + 1)) * np.exp(-t / 0.0035)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.006)
    return (nz * 0.35 + s * 0.65) * amp


def thud(f0=130, f1=42, dur=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.07)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2)
    s = np.tanh(2.2 * s) * 0.75
    nz = lowpass(rng.standard_normal(n), 400) * np.exp(-t / 0.03) * 0.6
    return s + nz


def tap(f=170, dur=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.035)
    c = lowpass(rng.standard_normal(n), 1500) * np.exp(-t / 0.004) * 0.5
    return (s + c) * np.minimum(1, t / 0.002)


def chime(f=1319, dur=1.4, amp=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for m, a, tau in ((1.0, 1.0, 0.55), (2.0, 0.32, 0.32), (3.01, 0.16, 0.2), (4.2, 0.07, 0.12)):
        s += a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / tau)
    return s * np.minimum(1, t / 0.004) * amp * 0.7


def click():
    a = tick(1700, 0.04, 1.0); b = tick(1000, 0.04, 0.8)
    out = np.zeros(int(0.12 * SR))
    out[:len(a)] += a
    j = int(0.07 * SR); out[j:j + len(b)] += b
    th = tap(150, 0.1) * 0.6; out[:len(th)] += th
    return out


def sparkle(n_blips=7, span=0.35, amp=0.6):
    n = int((span + 0.25) * SR)
    out = np.zeros(n)
    for _ in range(n_blips):
        f = rng.uniform(2600, 6200)
        st = int(rng.uniform(0, span) * SR)
        d = int(0.16 * SR)
        t = np.arange(d) / SR
        b = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.045) * np.minimum(1, t / 0.002)
        out[st:st + d] += b[:max(0, min(d, n - st))] * rng.uniform(0.4, 1.0)
    return out * amp


def glide(f0, f1, dur, amp=1.0):
    n = int(dur * SR)
    s = np.sin(2 * np.pi * np.cumsum(np.geomspace(f0, f1, n)) / SR)
    return s * (np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5) * amp


def riser(dur=0.65, f_hi=7000):
    n = int(dur * SR)
    y = svf_band(rng.standard_normal(n), np.geomspace(250, f_hi, n), 1.2)
    y /= (np.max(np.abs(y)) + 1e-9)
    t = np.linspace(0, 1, n)
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(220, 1800, n)) / SR) * 0.3
    return (y * 0.9 + tone) * t ** 2.2


def zap(dur=0.14):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = svf_band(rng.standard_normal(n), np.geomspace(5000, 900, n), 2.5)
    y /= (np.max(np.abs(y)) + 1e-9)
    return y * np.exp(-t / 0.05)


def crash(dur=1.8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = highpass(rng.standard_normal(n), 3500, 2)
    return x * np.exp(-t / 0.55) * np.minimum(1, t / 0.002) * 0.6


def reverse_swell(dur=0.8, f=2000):
    """Noise swell that grows into a hit (like a reversed cymbal)."""
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    x = bandpass(rng.standard_normal(n), 900, 9000)
    return x * t ** 3


def note(n):  # MIDI -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)

# =============================== SFX v2 ===============================
def boom(dur=1.2):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 38 + 70 * np.exp(-t / 0.08)
    s = np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.45))
    nz = lowpass(rng.standard_normal(n), 300) * np.exp(-t / 0.12) * 0.5
    return s + nz

def snap():
    n = int(0.06 * SR); t = np.arange(n) / SR
    return highpass(rng.standard_normal(n), 2500) * np.exp(-t / 0.008)

def glass(f=3200, dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.06) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.03)
    return s * np.minimum(1, t / 0.001) * 0.6

def marker(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 900, 3200)
    env = np.minimum(1, t / 0.03) * np.minimum(1, (dur - t) / 0.06) * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * t))
    return x * env * 0.45

def thock():
    n = int(0.07 * SR); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * rng.uniform(170, 210) * t) * np.exp(-t / 0.012)
    clk = bandpass(rng.standard_normal(n), 700, 2600) * np.exp(-t / 0.006)
    return body * 0.8 + clk * 0.7

def shimmer_up(dur=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for k, f0 in enumerate((880, 1320, 1760)):
        f = np.geomspace(f0 * 0.7, f0 * 1.4, n)
        s += np.sin(2 * np.pi * np.cumsum(f) / SR + k) * (0.6 - 0.15 * k)
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.2
    return s * env * 0.5

def soft_whoosh(dur=0.5, f0=400, f1=2500):
    return whoosh(dur, f0, f1, q=0.7, peak=0.5)

SFX = 0.9
def sp(sig, t, g=1.0, pan=0.0): place(sig, t, g * SFX, pan)

def hop(dur=0.18):
    """Small rising swish for a hop (upward pitch, no 'bloop')."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.geomspace(500, 1400, n)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) ** 2
    return s * 0.35 + swipe(dur, 1500, 6000, 0.6) * 0.6

def crumble(dur=1.4):
    """Hundreds of tiny clicks thinning out = pixels raining down."""
    n = int(dur * SR); out = np.zeros(n)
    for k in range(220):
        tt = (rng.random() ** 1.8) * (dur - 0.05)
        j = int(tt * SR); c = tick(rng.uniform(1500, 6000), 0.02, rng.uniform(0.2, 0.9))
        out[j:j + len(c)] += c[:max(0, min(len(c), n - j))]
    return out * 0.5

def gravel(dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 300, 2500) * (rng.random(n) < 0.08)
    return lowpass(x, 3000) * np.exp(-t / 0.2) * 3

def motor(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = 0.6 * np.sin(2 * np.pi * 62 * t) + 0.3 * np.sin(2 * np.pi * 124 * t) + 0.15 * np.sin(2 * np.pi * 186 * t)
    s *= 0.7 + 0.3 * np.sin(2 * np.pi * 9 * t)
    nz = bandpass(rng.standard_normal(n), 200, 900) * 0.25
    env = np.minimum(1, t / 0.08) * np.minimum(1, (dur - t) / 0.12)
    return (s + nz) * env * 0.5

def clank():
    n = int(0.6 * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for f, a, tau in ((420, 1, .12), (1130, .6, .08), (2210, .4, .05), (3170, .25, .04)):
        s += a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    return s * 0.35 * np.minimum(1, t / 0.001)



# =================== gece-gunduz: rubato FM steel-pan phrases + formant 'aah' choir pads + soft sub drone; C major (day) -> A minor (night) -> C Lydian into the tagline; bright/airy -> hushed -> warm (NO beat) ===================
def pan_steel(f, vel=1.0, dur=1.6):
    n = int(dur * SR); tt = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * 1.0 * tt) * 1.6 * np.exp(-tt / 0.05)
    s = np.sin(2 * np.pi * f * tt + mod) * np.exp(-tt / 0.55)
    s += 0.35 * np.sin(2 * np.pi * f * 2.0 * tt + 0.5 * mod) * np.exp(-tt / 0.3)
    s += 0.18 * np.sin(2 * np.pi * f * 3.0 * tt) * np.exp(-tt / 0.15)
    s *= (1 + 0.06 * np.sin(2 * np.pi * 5.5 * tt) * np.exp(-tt / 0.6))
    return s * np.minimum(1, tt / 0.004) * vel * 0.45
def choir(freqs, dur, att=1.0, rel=1.4, vowel=(700, 1150, 2800)):
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for dt in (-0.004, 0.0, 0.0045):
            ph = 2 * np.pi * np.cumsum(np.full(n, f * (1 + dt)) * (1 + 0.003 * np.sin(2 * np.pi * rng.uniform(4.5, 5.5) * tt))) / SR + rng.uniform(0, 6)
            x += signal.sawtooth(ph) * 0.33
    x += 0.15 * rng.standard_normal(n)
    y = np.zeros(n)
    for fc, g in zip(vowel, (1.0, 0.6, 0.25)):
        y += bandpass(x, fc * 0.85, fc * 1.15) * g
    env = np.minimum(1, (tt / att) ** 1.4) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return y * env / len(freqs) * 0.9
def sub(f, dur, att=1.0, rel=1.2):
    n = int(dur * SR); tt = np.arange(n) / SR
    env = np.minimum(1, tt / att) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return (np.sin(2 * np.pi * f * tt) + 0.2 * np.sin(4 * np.pi * f * tt)) * env * 0.5
def mp(sig, t, g=1.0, pan=0.0): place(sig, max(0, t), g, pan, "music")
# day: C  Em/B  Am  F ; evening: Dm7 G ; night: Am  F  Dm ; morning: C  F#-Lydian colour (D/C) ; tagline: C  Fmaj7  C
CH = [(0.0, 2.75, [36, 60, 64, 67]), (2.75, 5.45, [35, 59, 64, 67]), (5.45, 8.3, [33, 60, 64, 69]), (8.3, 11.0, [41, 60, 65, 69]),
      (11.0, 12.8, [38, 60, 65, 69]), (12.8, 14.9, [33, 57, 60, 64]), (14.9, 16.9, [29, 57, 60, 65]), (16.9, 19.6, [36, 62, 66, 69]),
      (19.6, 21.45, [36, 64, 67, 72]), (21.45, 23.2, [29, 64, 69, 72]), (23.2, 25.5, [36, 60, 64, 67])]
for i, (a, b, ns) in enumerate(CH):
    st = a - (0 if a == 0 else 0.5)
    night = 12.8 <= a < 16.9
    vw = (500, 900, 2500) if night else (700, 1150, 2800)
    mp(choir([note(m) for m in ns[1:]], b - a + 1.6, att=0.05 if a == 0 else 1.0, vowel=vw), st, 0.75 if not night else 0.6, 0.12 * (-1) ** i)
    mp(sub(note(ns[0] + 12), b - a + 1.4, att=0.05 if a == 0 else 0.8), st, 0.55)
    tt0 = a + 0.08
    if not night:
        for k, m in enumerate(ns[1:] + [ns[1] + 12]):
            tt0 += rng.uniform(0.08, 0.2); mp(pan_steel(note(m + 12), 0.5, 1.4), tt0, 0.22, -0.4 + 0.25 * k)
# free steel-pan melody (rubato, irregular spacing)
ML = [(0.1, 79, 1.0), (0.85, 76, 0.7), (1.4, 84, 1.1), (2.9, 83, 0.9), (3.5, 79, 0.8), (4.6, 81, 1.2), (5.6, 84, 0.8), (6.15, 81, 0.6), (6.9, 88, 1.2),
      (8.4, 84, 0.9), (9.1, 86, 0.7), (9.9, 81, 1.2), (11.1, 77, 0.8), (11.9, 81, 1.0), (13.0, 76, 1.2), (14.0, 72, 0.9), (14.9, 77, 0.8), (15.9, 76, 1.2),
      (17.0, 78, 0.8), (17.6, 81, 0.7), (18.3, 86, 1.2), (19.65, 88, 1.0), (20.5, 84, 0.8), (21.5, 91, 1.4), (22.9, 88, 0.8), (23.5, 84, 1.6)]
for t0, m, d in ML:
    v = 0.6 if 12.8 <= t0 < 16.9 else 0.9
    mp(pan_steel(note(m), v, d + 1.0), t0, 0.5, 0.2)
mp(choir([note(m) for m in [62, 66, 69, 74, 78]], 3.2, 2.3, 0.4), 16.6, 0.6)   # swell into the tagline
# =================== gece-gunduz SFX: clock-roll flutter (time passing), soft rubber 'tok' taps, wooden-type 'clack' + small bell (log entry), mail-slot thunk + pan chord (booking), two-tone steel-pan message, owl hoot + irregular cricket chirps (night), morning bird twitters, felt pin ===================
def flutter(dur=0.5):
    """Time rolling: fluttery card-flip noise with a rising airy tone (irregular flaps, not a pulse)."""
    n = int(dur * SR); tt = np.arange(n) / SR; out = np.zeros(n)
    tpos = np.sort(rng.uniform(0, dur - 0.03, 14))
    for tp in tpos:
        j = int(tp * SR); c = bandpass(rng.standard_normal(int(0.03 * SR)), 1200, 6000) * np.exp(-np.arange(int(0.03 * SR)) / SR / 0.006)
        out[j:j + len(c)] += c[:max(0, min(len(c), n - j))] * rng.uniform(0.3, 1.0)
    air = whoosh(dur, 600, 4000, 0.9, 0.5) * 0.5
    return (out * 0.7 + air[:n]) * np.sin(np.pi * tt / dur) ** 0.5
def tok():
    n = int(0.12 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * 520 * tt * (1 - 0.6 * tt)) * np.exp(-tt / 0.02) * 0.9 + bandpass(rng.standard_normal(n), 1500, 5000) * np.exp(-tt / 0.004) * 0.4
def clack():
    n = int(0.2 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 900 * tt) + 0.5 * np.sin(2 * np.pi * 2300 * tt)) * np.exp(-tt / 0.012) + bandpass(rng.standard_normal(n), 1000, 4000) * np.exp(-tt / 0.005) * 0.6
def thunk():
    n = int(0.35 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * 140 * tt * (1 - 0.4 * tt)) * np.exp(-tt / 0.06) + lowpass(rng.standard_normal(n), 1200) * np.exp(-tt / 0.015) * 0.6
def owl():
    n = int(1.3 * SR); tt = np.arange(n) / SR; out = np.zeros(n)
    for st, d, f in ((0.0, 0.32, 410), (0.5, 0.6, 390)):
        m = int(d * SR); t2 = np.arange(m) / SR
        fr = f * (1 + 0.04 * np.sin(np.pi * t2 / d))
        s = np.sin(2 * np.pi * np.cumsum(fr) / SR) + 0.1 * bandpass(rng.standard_normal(m), 300, 900)
        s *= np.sin(np.pi * t2 / d) ** 1.5
        j = int(st * SR); out[j:j + m] += s
    return out * 0.6
def crickets(dur):
    n = int(dur * SR); out = np.zeros(n); tp = 0.05
    while tp < dur - 0.2:
        m = int(rng.uniform(0.04, 0.09) * SR); t2 = np.arange(m) / SR; f = rng.uniform(4200, 4800)
        s = np.sin(2 * np.pi * f * t2) * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(55, 75) * t2)) * np.sin(np.pi * t2 / t2[-1])
        j = int(tp * SR); out[j:j + m] += s[:max(0, min(m, n - j))] * rng.uniform(0.2, 0.8)
        tp += rng.uniform(0.09, 0.55)
    tt = np.arange(n) / SR
    return out * np.minimum(1, tt / 0.4) * np.minimum(1, (dur - tt) / 0.5) * 0.35
def birds(dur):
    n = int(dur * SR); out = np.zeros(n)
    for _ in range(7):
        m = int(rng.uniform(0.06, 0.14) * SR); t2 = np.arange(m) / SR; f0 = rng.uniform(2800, 4200)
        f = f0 * (1 + 0.35 * np.sin(np.pi * t2 / t2[-1] * rng.uniform(1, 2.5)))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t2 / t2[-1])
        j = int(rng.uniform(0, dur - 0.15) * SR); out[j:j + m] += s * rng.uniform(0.3, 0.8)
    return out * 0.4
CLK = T["clk"]
for i in range(1, len(CLK)):
    a, b = CLK[i - 1], CLK[i]
    if b[1] != a[1]: sp(flutter(b[0] - a[0] + 0.1), a[0], 0.32, -0.4)
sp(hop(0.3), T["curIn"], 0.15, 0.4)
TAPS = [T["pk"], T["d1"], T["h1"], T["btn"], T["wa"], T["ptap"], T["d2"], T["h2"], T["btn2"]]
for k, tp in enumerate(TAPS): sp(tok(), tp, 0.45, 0.35)
for k, tl in enumerate(T["log"]):
    sp(swipe(0.3, 1200, 6000, 0.7), tl - 0.32, 0.18, 0.0); sp(clack(), tl, 0.4, -0.45); sp(chime([1568, 1760, 1976, 2093, 2349][k], 0.9, 0.8), tl + 0.04, 0.18, -0.45)
for a, b, f, g in T["sc"]: sp(soft_whoosh(b - a, 500, 1600), a, 0.3, 0.4)
sp(pan_steel(note(88), 0.8, 1.0), T["pk"] + 0.03, 0.25, 0.4)
for bt in (T["btn"], T["btn2"]):
    sp(thunk(), bt + 0.02, 0.5, 0.3)
    for j, m in enumerate((72, 76, 79, 84)): sp(pan_steel(note(m), 0.7, 1.2), bt + 0.12 + j * 0.05, 0.22, 0.3)
sp(sparkle(8, 0.3, 0.5), T["toast"], 0.2)
sp(pan_steel(note(84), 0.9, 0.6), T["n1"], 0.4, -0.3); sp(pan_steel(note(91), 0.9, 1.0), T["n1"] + 0.16, 0.4, -0.3)
sp(soft_whoosh(0.35, 2000, 500), T["pin"] - 0.05, 0.2); sp(thud(160, 60, 0.4), T["pin"] + 0.35, 0.35)
sp(crickets(T["day0"] - T["night0"] + 0.3), T["night0"], 0.5, 0.5); sp(owl(), T["night1"] + 0.1, 0.35, -0.5)
sp(birds(1.4), T["day1"] - 0.2, 0.45, 0.4)
sp(soft_whoosh(0.7, 300, 1500), T["mv0"], 0.3)
sp(pan_steel(note(86), 0.9, 0.6), T["n2"], 0.35, -0.3); sp(pan_steel(note(93), 0.9, 1.0), T["n2"] + 0.16, 0.35, -0.3)
sp(pan_steel(note(84), 0.8, 0.6), T["n3"], 0.3, 0.3); sp(pan_steel(note(91), 0.8, 1.0), T["n3"] + 0.16, 0.3, 0.3)
sp(shimmer_up(0.8), T["twave"], 0.25); sp(sparkle(12, 0.6, 0.7), T["glint"], 0.3); sp(hop(0.3), 18.3, 0.12, 0.6)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.18)
sp(boom(1.4), T["drop"], 0.35); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.25)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.28)
sp(hop(0.3), T["cur0"], 0.25, 0.2); sp(shimmer_up(0.5), T["wave2_0"], 0.25, -0.2)
sp(tok(), T["click2"], 0.5); sp(sparkle(10, 0.4, 0.7), T["click2"] + 0.02, 0.3)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(pan_steel(note(91), 0.8, 2.0), T["pill"], 0.3)
# ------------------------------ reverb + mix -----------------------------
def make_ir(seed, tau=0.32):
    r = np.random.default_rng(seed); n = int(1.6 * SR); t = np.arange(n) / SR
    ir = lowpass(r.standard_normal(n) * np.exp(-t / tau), 6000); ir[:int(0.012 * SR)] = 0
    return ir / np.sqrt(np.sum(ir ** 2))
S_L = S_L + signal.fftconvolve(S_L, make_ir(1))[:N] * 0.18
S_R = S_R + signal.fftconvolve(S_R, make_ir(2))[:N] * 0.18
M_L = M_L + signal.fftconvolve(M_L, make_ir(3, 0.7))[:N] * 0.22
M_R = M_R + signal.fftconvolve(M_R, make_ir(4, 0.7))[:N] * 0.22
mpk = max(np.max(np.abs(M_L)), np.max(np.abs(M_R))); spk = max(np.max(np.abs(S_L)), np.max(np.abs(S_R)))
L = S_L / spk * 0.55 + M_L / mpk * 0.8
R = S_R / spk * 0.55 + M_R / mpk * 0.8
t_all = np.arange(N) / SR
env = np.clip(t_all / 0.02, 0, 1) * np.clip((DURATION - t_all) / 1.2, 0, 1)
L *= env; R *= env
L = highpass(L, 35, 1); R = highpass(R, 35, 1)
peak = max(np.max(np.abs(L)), np.max(np.abs(R))); L /= peak; R /= peak
L = np.tanh(1.3 * L) / np.tanh(1.3) * 0.92; R = np.tanh(1.3 * R) / np.tanh(1.3) * 0.92
n_out = int(DURATION * SR)
out = np.stack([L[:n_out], R[:n_out]], axis=1)
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/7652eee7-6cde-5c1e-b507-79adb334b50d/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
