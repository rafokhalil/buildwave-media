import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1231)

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



# =================== her-ekran: rubato kalimba (inharmonic tines, loosely rolled chords) + soft clarinet melody (odd harmonics, breath) + bowed-glass pads (slow swells, gentle beating); F major (Dm7, Bbmaj7, C/E, Am, Gm7 colours), airy/cruising, glass swell into the tagline (NO beat) ===================
def kal(f, vel=1.0, dur=2.2):
    n = int(dur * SR); tt = np.arange(n) / SR; s = np.zeros(n)
    for m, a, tau in ((1, 1.0, 0.9), (5.4, 0.18, 0.12), (8.9, 0.07, 0.06), (2.0, 0.08, 0.4)):
        s += a * np.sin(2 * np.pi * f * m * tt + rng.uniform(0, 6)) * np.exp(-tt / tau)
    tk = bandpass(rng.standard_normal(n), 2000, 6000) * np.exp(-tt / 0.004) * 0.12
    return (s + tk) * np.minimum(1, tt / 0.002) * vel * 0.45
def clar(f, dur, vel=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 4.6 * tt) * np.minimum(1, np.maximum(0, tt - 0.3) / 0.5)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    s = np.sin(ph) + 0.42 * np.sin(3 * ph) + 0.2 * np.sin(5 * ph) + 0.08 * np.sin(7 * ph) + 0.05 * np.sin(2 * ph)
    s = lowpass(s, 2600, 2)
    br = bandpass(rng.standard_normal(n), f * 1.5, min(f * 4, 9000)) * 0.08
    env = np.minimum(1, tt / 0.12) * np.minimum(1, np.maximum(0, (dur - tt) / 0.3))
    return (s + br) * env * vel * 0.3
def glasspad(freqs, dur, att=1.5, rel=1.6):
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for dt in (-0.0025, 0.0025):
            x += np.sin(2 * np.pi * f * (1 + dt) * tt + rng.uniform(0, 6)) * (1 + 0.25 * np.sin(2 * np.pi * 0.3 * tt + rng.uniform(0, 6)))
            x += 0.15 * np.sin(2 * np.pi * 2 * f * (1 + dt) * tt)
    env = np.minimum(1, (tt / att) ** 1.6) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return x * env / len(freqs) * 0.5
def mp(sig, t, g=1.0, pan=0.0): place(sig, max(0, t), g, pan, "music")
# F  Dm7  Bbmaj7  C/E  Am  Bb  Gm7  Bbmaj7 Csus C  F  Bb/F  F
CH = [(0.0, 2.75, [41, 57, 60, 65]), (2.75, 5.45, [38, 57, 60, 65]), (5.45, 8.3, [34, 57, 62, 65]), (8.3, 11.0, [40, 55, 60, 64]),
      (11.0, 12.8, [45, 57, 60, 64]), (12.8, 14.9, [46, 58, 62, 65]), (14.9, 16.9, [43, 58, 62, 65]), (16.9, 19.6, [46, 57, 62, 69]),
      (19.6, 21.45, [48, 60, 65, 67]), (21.45, 23.2, [46, 58, 62, 65]), (23.2, 25.5, [41, 57, 60, 65])]
for i, (a, b, ns) in enumerate(CH):
    st = a - (0 if a == 0 else 0.5)
    mp(glasspad([note(m) for m in ns], b - a + 1.6, att=0.05 if a == 0 else 1.2), st, 0.6, 0.2 * (-1) ** i)
    mp(glasspad([note(ns[0])], b - a + 1.2, att=0.05 if a == 0 else 0.8), st, 0.5)
    tt0 = a + 0.03
    for k, m in enumerate(ns[1:]):
        tt0 += rng.uniform(0.08, 0.22); mp(kal(note(m + 12), 0.55), tt0, 0.35, -0.35 + 0.35 * k)
    if b - a > 2.2:
        mp(kal(note(ns[2] + 24), 0.3), a + rng.uniform(1.1, 1.6), 0.25, 0.4)
ML = [(0.1, 72, 0.8), (0.85, 74, 0.5), (1.3, 77, 1.1), (2.9, 76, 0.6), (3.5, 74, 0.5), (4.0, 69, 1.2), (5.6, 70, 0.6), (6.25, 74, 0.6),
      (6.9, 77, 1.2), (8.45, 76, 0.6), (9.1, 79, 0.6), (9.7, 84, 1.2), (11.2, 81, 0.7), (11.9, 76, 0.8), (13.0, 77, 0.6), (13.6, 82, 1.1),
      (15.0, 81, 0.6), (15.6, 77, 0.6), (16.2, 74, 0.9), (17.1, 77, 0.7), (17.8, 81, 0.6), (18.4, 86, 1.3), (19.8, 84, 0.9), (20.7, 79, 0.7),
      (21.6, 82, 1.2), (22.9, 81, 0.7), (23.5, 77, 1.6)]
for t0, m, d in ML:
    mp(clar(note(m - 12), d + 0.35, 0.9), t0, 0.5, 0.15)
    mp(kal(note(m), 0.3, 1.4), t0 + 0.02, 0.12, 0.3)
mp(glasspad([note(m) for m in [53, 57, 60, 64, 69, 72]], 3.3, 2.4, 0.5), 16.5, 0.7)
# =================== her-ekran SFX: elastic rubber stretch + low engine purr (laptop squeezed into phone), soft window-latch click (grab), ratchet-wrench clicks (card), pneumatic air hiss (day), rubber tyre squeak (time), car key-fob double chirp (book), car door 'thunk' + warm glass ding (confirm), kalimba two-tone messages, tyre-roll whoosh (scroll), tyre thud (pin), glass tinkles (glints) ===================
def stretch(dur=0.9):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = np.geomspace(180, 90, n) * (1 + 0.03 * np.sin(2 * np.pi * 23 * tt))
    s = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * 0.5
    s = svf_band(s, np.geomspace(1800, 500, n), 2.5)
    return s * np.sin(np.pi * tt / dur) ** 0.7 * 0.6
def latch():
    n = int(0.08 * SR); tt = np.arange(n) / SR
    return (bandpass(rng.standard_normal(n), 1500, 5000) * np.exp(-tt / 0.006) + 0.5 * np.sin(2 * np.pi * 900 * tt) * np.exp(-tt / 0.015)) * 0.8
def ratchet(k=4):
    out = np.zeros(int(0.35 * SR))
    for j in range(k):
        c = tick(rng.uniform(2300, 3000), 0.025, 0.8); i0 = int((j * 0.055 + rng.uniform(0, 0.012)) * SR); out[i0:i0 + len(c)] += c
    return out
def airhiss(dur=0.4):
    n = int(dur * SR); tt = np.arange(n) / SR
    return highpass(rng.standard_normal(n), 3000) * np.minimum(1, tt / 0.02) * np.exp(-tt / 0.12) * 0.35
def squeak():
    n = int(0.16 * SR); tt = np.arange(n) / SR
    f = 1300 + 300 * np.sin(np.pi * tt / tt[-1])
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) * 0.3
def fob():
    out = np.zeros(int(0.4 * SR))
    for j, f in enumerate((2700, 3200)):
        n = int(0.07 * SR); tt = np.arange(n) / SR
        s = np.sign(np.sin(2 * np.pi * f * tt)) * 0.2 * np.minimum(1, tt / 0.004) * np.minimum(1, (0.07 - tt) / 0.01)
        i0 = int(j * 0.12 * SR); out[i0:i0 + n] += lowpass(s, 6000)
    return out
def door():
    n = int(0.5 * SR); tt = np.arange(n) / SR
    s = lowpass(rng.standard_normal(n), 400) * np.exp(-tt / 0.05) * 2 + np.sin(2 * np.pi * 75 * tt) * np.exp(-tt / 0.09)
    return s * 0.6
def tyre():
    n = int(0.5 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 60 * tt) * np.exp(-tt / 0.08) + lowpass(rng.standard_normal(n), 300) * np.exp(-tt / 0.03)) * 0.7
def roll(dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    return bandpass(rng.standard_normal(n), 250, 1400) * np.sin(np.pi * tt / dur) ** 1.2 * 0.5
def tinkle(n_=6, span=0.5):
    out = np.zeros(int((span + 0.5) * SR))
    for j in range(n_):
        g = glass(rng.uniform(3500, 6500), 0.3); i0 = int(rng.uniform(0, span) * SR); out[i0:i0 + len(g)] += g * rng.uniform(0.3, 0.8)
    return out
sp(soft_whoosh(0.4, 600, 3000), T["curIn"] + 0.2, 0.15, 0.5)
sp(latch(), T["pk0"], 0.5, 0.4)
sp(stretch(T["ex1"] - T["ex0"] + 0.1), T["ex0"], 0.5, 0.2); sp(motor(T["ex1"] - T["ex0"]), T["ex0"], 0.25); sp(shimmer_up(0.8), T["ex1"] - 0.1, 0.3)
for tp in (T["pk"], T["d1"], T["h1"], T["btn"], T["ord"], T["wa"], T["ptap"]): sp(latch(), tp, 0.3, 0.3)
sp(ratchet(), T["pk"] + 0.03, 0.5, 0.3)
for a, b, f, g in T["sc"]: sp(roll(b - a), a, 0.4, 0.4)
sp(airhiss(), T["d1"] + 0.02, 0.5, 0.2); sp(squeak(), T["h1"] + 0.02, 0.5, -0.2)
sp(fob(), T["btn"] + 0.04, 0.45, 0.2); sp(glass(3900, 0.3), T["cart"], 0.4, 0.5)
sp(door(), T["ord"] + 0.03, 0.6, 0.1); sp(chime(1397, 1.4, 0.9), T["ord"] + 0.3, 0.28, 0.1); sp(tinkle(5, 0.3), T["toast"], 0.3)
for tn, pn in ((T["n1"], -0.3), (T["n2"], -0.3), (T["n3"], 0.3)):
    sp(kal(note(84), 0.8, 1.0), tn, 0.6, pn); sp(kal(note(91), 0.8, 1.2), tn + 0.11, 0.6, pn)
sp(soft_whoosh(0.35, 2000, 500), T["pin"] - 0.05, 0.2); sp(tyre(), T["pin"] + 0.35, 0.6)
sp(tinkle(8, 0.7), T["glint"], 0.45); sp(shimmer_up(0.8), T["twave"], 0.25)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.18)
sp(boom(1.4), T["drop"], 0.35); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.25)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.28)
sp(soft_whoosh(0.3, 800, 3000), T["cur0"], 0.2, 0.2); sp(shimmer_up(0.5), T["wave2_0"], 0.25, -0.2)
sp(latch(), T["click2"], 0.5); sp(tinkle(5, 0.4), T["click2"] + 0.02, 0.35)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(kal(note(77), 0.8, 2.5), T["pill"], 0.4)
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
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/b752501c-1b42-51f7-8523-39b091e234a2/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
