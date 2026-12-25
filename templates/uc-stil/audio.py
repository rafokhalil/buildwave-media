import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1225)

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




# =================== uc-stil: rubato soft-mallet vibraphone (motor off) + reed harmonium pads + airy glass shimmer, Bb major w/ Lydian E, bright/playful (NO beat) ===================
def vibe(f, vel=1.0, dur=3.0):  # vibraphone bar: fundamental + 4x partial, soft mallet, long decay, no tremolo
    n = int(dur * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 1.4) + 0.28 * np.sin(2 * np.pi * f * 4.0 * tt) * np.exp(-tt / 0.35) + 0.1 * np.sin(2 * np.pi * f * 10.0 * tt) * np.exp(-tt / 0.06)
    x += lowpass(rng.standard_normal(n), 2500) * np.exp(-tt / 0.004) * 0.15
    return x * np.minimum(1, tt / 0.004) * vel * 0.4
def harmonium(freqs, dur, att=0.9, rel=1.2):  # reed organ: pulse-ish waves, gentle bellows swell
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    bell = 1 + 0.06 * np.sin(2 * np.pi * 0.35 * tt + rng.uniform(0, 6))
    for f in freqs:
        for d in (-0.6, 0.5):
            ph = 2 * np.pi * (f + d) * tt + rng.uniform(0, 6)
            x += signal.square(ph, 0.3) * 0.5 + np.sin(ph) * 0.5
    env = np.minimum(1, (tt / att) ** 1.3) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    x = lowpass(x, 1300, 2) * env * bell
    return x / len(freqs) * 0.32
def airglass(f, dur):  # airy sine cluster with slow swell
    n = int(dur * SR); tt = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * m * tt + m) * a for m, a in ((1, 1), (1.5, .4), (2, .3)))
    return x * np.sin(np.pi * tt / dur) ** 2 * 0.25
def mp(sig, t, g=1.0, pan=0.0): place(sig, max(0, t), g, pan, "music")
# Bb – Gm7 – Ebmaj7(#11) – F – Dm7 – Eb – Cm7 – Fsus – Bb – Eb – F – Bb
CH = [(0.0, 2.75, [46, 62, 65, 70, 74]), (2.75, 5.45, [43, 62, 65, 67, 70]), (5.45, 8.3, [39, 62, 67, 69, 70]), (8.3, 11.0, [41, 60, 65, 69, 72]),
      (11.0, 12.8, [38, 60, 65, 69, 72]), (12.8, 14.9, [39, 63, 67, 70, 74]), (14.9, 16.9, [48, 63, 67, 70, 75]), (16.9, 19.6, [41, 60, 65, 70, 72]),
      (19.6, 21.45, [46, 62, 65, 70, 77]), (21.45, 23.2, [39, 62, 67, 70, 74]), (23.2, 25.5, [46, 62, 65, 70, 74])]
for i, (a, b, ns) in enumerate(CH):
    st = a - (0 if a == 0 else 0.35)
    mp(harmonium([note(m) for m in ns[1:4]], b - a + 1.4, att=0.06 if a == 0 else 0.9), st, 0.55)
    mp(harmonium([note(ns[0] + 12)], b - a + 1.2, att=0.06 if a == 0 else 0.6), st, 0.4)
    seq = ns[1:] if i % 2 == 0 else ns[1:][::-1]
    tt0 = a + 0.05
    for k, m in enumerate(seq[:3 + (i % 2)]):
        tt0 += rng.uniform(0.07, 0.16)
        mp(vibe(note(m), 0.4 + 0.05 * k, 2.6), tt0, 0.35, -0.4 + 0.25 * k)
# free vibraphone melody (rubato, uneven gaps)
VM = [(0.25, 77, .75), (0.8, 82, .6), (1.6, 81, .7), (2.3, 77, .55), (3.2, 79, .65), (4.25, 82, .7), (4.8, 86, .6), (6.1, 84, .65), (6.75, 81, .55),
      (7.4, 88, .6), (8.6, 84, .65), (9.4, 81, .55), (10.3, 89, .75), (11.4, 86, .6), (12.0, 84, .55), (13.0, 87, .6), (13.7, 91, .7), (14.5, 89, .55),
      (15.4, 87, .6), (16.3, 84, .55), (17.1, 89, .7), (17.8, 94, .75), (18.5, 93, .6), (19.7, 89, .75), (20.5, 86, .55), (21.6, 94, .6), (22.7, 89, .55), (23.6, 86, .6), (24.2, 82, .45)]
for t0, m, v in VM: mp(vibe(note(m), v, 3.0), t0, 0.7, 0.3 * np.sin(t0 * 1.7))
mp(airglass(note(70), 3.0), 16.6, 0.5); mp(airglass(note(77), 3.2), 19.2, 0.4)
mp(harmonium([note(m) for m in [58, 65, 70, 74, 77]], 2.6, 2.2, 0.3), 17.0, 0.55)

# =================== uc-stil SFX: paint-roller squish + swatch-card flip (style swaps), plastic button clicks, squeaky toy + coin clink (cart), counter bell (order), vibe two-tone msg, rubber pin landing, cloth scrolls ===================
def roller(dur=0.75):  # wet paint roller: low filtered noise with sticky crackle
    n = int(dur * SR); tt = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 200, 1400) * (0.6 + 0.4 * (rng.random(n) < 0.12))
    x += bandpass(rng.standard_normal(n), 2000, 5000) * (rng.random(n) < 0.02) * 2
    return x * np.sin(np.pi * tt / dur) ** 0.8 * 0.6
def flip():  # card swatch flip
    out = np.zeros(int(0.2 * SR)); a = swipe(0.08, 2500, 6000, 0.7); out[:len(a)] += a
    b = tick(900, 0.05, 0.8); j = int(0.07 * SR); out[j:j + len(b)] += b
    return out
def pclick():  # plastic button
    n = int(0.06 * SR); tt = np.arange(n) / SR
    return (bandpass(rng.standard_normal(n), 2000, 7000) * np.exp(-tt / 0.004) + np.sin(2 * np.pi * 900 * tt) * np.exp(-tt / 0.01) * 0.5) * 0.8
def squeak(f0=900, f1=1500, dur=0.22):  # rubber squeaky toy (rising, nasal)
    n = int(dur * SR); tt = np.arange(n) / SR
    f = np.geomspace(f0, f1, n) * (1 + 0.03 * np.sin(2 * np.pi * 28 * tt))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = signal.square(ph, 0.25) * 0.4 + np.sin(ph) * 0.6
    return bandpass(x, 600, 4000) * np.sin(np.pi * tt / dur) ** 0.6 * 0.5
def coin():
    n = int(0.5 * SR); tt = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / d) for f, a, d in ((4200, 1, .12), (5600, .6, .08), (7100, .3, .05))) * 0.3
def counter_bell():
    n = int(1.6 * SR); tt = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / d) for f, a, d in ((2093, 1, .7), (5420, .4, .3), (7900, .15, .12))) * np.minimum(1, tt / 0.001) * 0.4
def rubber(dur=0.3):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 160 + 120 * np.exp(-tt / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.07) * 0.8
def cloth(dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    return bandpass(rng.standard_normal(n), 700, 3500) * np.sin(np.pi * tt / dur) ** 1.2 * 0.4
sp(vibe(note(70), 0.8, 2.0), 0.0, 0.5); sp(airglass(note(82), 0.9), 0.0, 0.3)
sp(hop(0.3), T["curIn"], 0.15, 0.4)
for k in range(3): sp(flip(), 2.85 + k * 0.12, 0.3, -0.6)
for ts, th in T["sw"]:
    sp(pclick(), ts, 0.55, -0.6); sp(flip(), ts + 0.03, 0.35, -0.5)
    sp(roller(T["wdur"]), ts + 0.1, 0.55, 0.0); sp(shimmer_up(T["wdur"]), ts + 0.12, 0.25); sp(sparkle(6, 0.3, 0.5), ts + 0.1 + T["wdur"] - 0.15, 0.2)
sp(vibe(note(89), 0.8, 1.6), T["pick"], 0.45, -0.5); sp(sparkle(8, 0.35, 0.6), T["pick"] + 0.03, 0.25, -0.5)
sp(hop(0.25), 10.15, 0.1)
for tt, f in ((T["c1"], 900), (T["c2"], 1050)):
    sp(pclick(), tt, 0.5); sp(squeak(f, f * 1.6), tt + 0.03, 0.45); sp(coin(), tt + 0.1, 0.3, 0.5)
for a, b, f, g in T["sc"]: sp(cloth(b - a + 0.1), a, 0.4, 0.2)
sp(pclick(), T["btn"], 0.55); sp(counter_bell(), T["btn"] + 0.05, 0.5); sp(sparkle(8, 0.3, 0.5), T["toast"], 0.2)
sp(vibe(note(82), 0.7, 1.0), T["n1"], 0.5, -0.3); sp(vibe(note(89), 0.7, 1.0), T["n1"] + 0.13, 0.5, -0.3)
sp(soft_whoosh(0.35, 2000, 500), T["pin"] - 0.05, 0.2); sp(rubber(), T["pin"] + 0.35, 0.6); sp(pclick(), T["ptap"], 0.45); sp(flip(), T["ptap"] + 0.05, 0.25)
sp(shimmer_up(0.8), T["twave"], 0.25); sp(sparkle(12, 0.6, 0.7), T["glint"], 0.3); sp(hop(0.3), 18.3, 0.12, 0.6)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.18)
sp(boom(1.4), T["drop"], 0.35); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.25)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.28)
sp(hop(0.3), T["cur0"], 0.25, 0.2); sp(shimmer_up(0.5), T["wave2_0"], 0.25, -0.2)
sp(pclick(), T["click2"], 0.5); sp(sparkle(10, 0.4, 0.7), T["click2"] + 0.02, 0.3)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(vibe(note(94), 0.8, 2.0), T["pill"], 0.35)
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
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/6b910e60-3524-55b8-a194-98a5ff774b63/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
