import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1217)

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



# =================== evvel-indi: rubato string ensemble + glass celesta + airy choir pads, A major / Lydian, airy & elegant (NO beat) ===================
def celesta(f, vel=1.0, dur=2.2):  # glassy celesta: bright FM attack, soft sine body, long shimmer
    n = int(dur * SR); tt = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * 3.5 * tt) * 1.4 * np.exp(-tt / 0.05)
    x = np.sin(2 * np.pi * f * tt + mod) * np.exp(-tt / 0.65) + 0.3 * np.sin(2 * np.pi * f * 4.0 * tt) * np.exp(-tt / 0.18)
    x *= np.minimum(1, tt / 0.002) * np.minimum(1, (dur - tt) / 0.3)
    return x * vel * 0.6
def ens(freqs, dur, att=1.0, rel=1.2, bright=2400, vib=5.0):  # bowed string ensemble, several detuned voices, slow vibrato
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for d in (-0.1, 0.0, 0.11):
            v = 1 + 0.0045 * np.sin(2 * np.pi * (vib + rng.uniform(-.4, .4)) * tt + rng.uniform(0, 6))
            ph = 2 * np.pi * np.cumsum(f * 2 ** (d / 12) * v) / SR
            x += signal.sawtooth(ph) * 0.4
    x = lowpass(lowpass(x, bright, 2), bright * 1.6, 1)
    env = np.minimum(1, (tt / att) ** 1.5) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return x * env / len(freqs)
def choir(freqs, dur, att=1.4, rel=1.4):  # airy "aah": breathy noise through vowel formants + soft sines
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for d in (-0.07, 0.08):
            ph = 2 * np.pi * np.cumsum(f * 2 ** (d / 12) * (1 + 0.003 * np.sin(2 * np.pi * 4.3 * tt))) / SR
            x += signal.sawtooth(ph, 0.5) * 0.5
    x = bandpass(x, 500, 1300, 2) * 1.2 + bandpass(x, 2300, 3200, 2) * 0.4 + bandpass(rng.standard_normal(n), 700, 3000) * 0.05
    env = np.minimum(1, tt / att) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return x * env / len(freqs)
def mp(sig, t, g=1.0, pan=0.0): place(sig, max(0, t), g, pan, "music")
# chords in A major with Lydian colour (D# in IV-chord moments), free durations following the scenes
CH = [(0.0, 2.75, [45, 57, 64, 68, 71]), (2.75, 4.75, [42, 57, 61, 64, 69]), (4.75, 6.45, [38, 57, 62, 66, 69]), (6.45, 8.35, [45, 57, 64, 69, 71]),
      (8.35, 10.05, [49, 56, 61, 64, 68]), (10.05, 12.45, [38, 54, 62, 66, 69]), (12.45, 15.0, [40, 56, 59, 64, 68]), (15.0, 16.5, [42, 54, 61, 64, 69]),
      (16.5, 18.0, [40, 56, 62, 64, 71]), (18.0, 20.0, [45, 57, 64, 69, 73]), (20.0, 22.0, [38, 57, 62, 66, 69]), (22.0, 24.5, [45, 57, 64, 68, 71])]
for i, (a, b, ns) in enumerate(CH):
    st = a - (0 if a == 0 else 0.35)
    mp(ens([note(m) for m in ns[1:]], b - a + 1.4, att=0.05 if a == 0 else 0.7, rel=1.1, bright=1900 if a < 18 else 2800), st, 0.62)
    mp(ens([note(ns[0])], b - a + 1.2, att=0.05 if a == 0 else 0.6, rel=1.0, bright=500, vib=4.2), st, 0.55)
    if i in (0, 3, 6, 9, 11): mp(choir([note(m + 12) for m in ns[2:4]], b - a + 1.6, 0.05 if a == 0 else 1.0, 1.4), st, 0.35)
# rubato celesta melody (irregular onsets, no grid)
MEL = [(0.04, 76, .8), (0.5, 80, .6), (0.83, 83, .75), (1.55, 81, .55), (2.2, 80, .5), (2.9, 78, .7), (3.45, 81, .6), (4.25, 76, .5),
       (5.0, 74, .6), (5.25, 78, .55), (5.55, 81, .6), (5.85, 85, .7), (6.2, 86, .85), (6.6, 88, .7), (7.45, 85, .65), (7.9, 83, .5),
       (8.5, 80, .65), (9.2, 85, .7), (9.55, 83, .5), (10.5, 81, .7), (10.7, 86, .6), (11.45, 85, .6), (12.0, 81, .45),
       (12.6, 80, .6), (13.15, 83, .55), (13.6, 88, .7), (14.3, 86, .5), (15.1, 85, .6), (15.7, 83, .5), (16.2, 81, .5),
       (16.6, 83, .5), (16.9, 86, .6), (17.2, 88, .75), (18.02, 88, .9), (18.04, 81, .6), (18.55, 92, .75), (19.25, 90, .55), (19.7, 88, .6),
       (20.35, 85, .55), (20.9, 86, .7), (21.45, 90, .55), (22.05, 88, .7), (22.7, 85, .5)]
for t0, m, v in MEL: mp(celesta(note(m), v, 2.4), t0, 0.62, 0.2 * np.sin(t0))
# cinematic swell into the tagline
mp(ens([note(m) for m in [57, 64, 69, 73, 76]], 2.2, 1.9, 0.2, 3200), 16.0, 0.5)

# =================== evvel-indi SFX: old CRT/dial glitch, felt error knocks, glass wipe, paper flicks, soft glassy UI ===================
def crt_buzz(dur=0.35):  # old monitor hum + static crackle
    n = int(dur * SR); tt = np.arange(n) / SR
    hum = signal.square(2 * np.pi * 100 * tt) * 0.15 + np.sin(2 * np.pi * 50 * tt) * 0.3
    st = highpass(rng.standard_normal(n), 3000) * (rng.random(n) < 0.05) * 1.2
    return lowpass(hum, 900) * np.exp(-tt / 0.2) + st * np.exp(-tt / 0.15)
def err_knock():  # muted felt knock with a dull second hit
    out = np.zeros(int(0.4 * SR)); a = thock(); b = thock()
    w = lowpass(rng.standard_normal(int(0.18 * SR)), 260) * np.exp(-np.arange(int(0.18 * SR)) / SR / 0.04) * 1.5
    out[:len(a)] += a * 1.2; out[:len(w)] += w; j = int(0.11 * SR); out[j:j + len(b)] += b * 0.8; return out
def glass_sweep(dur=1.3):  # rubbed-glass shimmer rising with the wipe
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for k, f0 in enumerate((1200, 1800, 2700, 3600)):
        f = np.geomspace(f0 * 0.8, f0 * 1.25, n)
        x += np.sin(2 * np.pi * np.cumsum(f) / SR + k) * (0.5 - 0.08 * k) * (1 + 0.3 * np.sin(2 * np.pi * (6 + k) * tt))
    return x * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.4 * 0.5
def paper_flick(dur=0.35):  # page/scroll flick: filtered noise with a slight papery grain
    n = int(dur * SR); tt = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 900, 6500) * (0.6 + 0.4 * (rng.random(n) < 0.3))
    return x * np.sin(np.pi * np.minimum(1, tt / dur)) ** 2 * 0.6
def glass_tap(f=3000):
    n = int(0.09 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) * 0.5 + np.sin(2 * np.pi * f * 1.5 * tt) * 0.2 + bandpass(rng.standard_normal(n), 3000, 9000) * 0.4) * np.exp(-tt / 0.012)
def pluck(f):  # little harp pluck for the heart
    n = int(0.8 * SR); tt = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * k * tt) * np.exp(-tt / (0.35 / k)) for k, a in ((1, 1), (2, .4), (3, .2))) * np.minimum(1, tt / 0.002) * 0.5
def two_bell(f1, f2):
    out = np.zeros(int(1.2 * SR)); a = celesta(f1, 0.8, 1.0); b = celesta(f2, 0.8, 1.1)
    out[:len(a)] += a; i = int(0.13 * SR); out[i:i + len(b)] += b[:len(out) - i]; return out
def felt_land():
    n = int(0.3 * SR); tt = np.arange(n) / SR
    return lowpass(rng.standard_normal(n), 300) * np.exp(-tt / 0.03) * 1.6 + bandpass(rng.standard_normal(n), 2000, 6000) * np.exp(-tt / 0.004) * 0.4
sp(crt_buzz(0.6), 0.0, 0.25); sp(glass_tap(2600), 0.02, 0.25)
sp(hop(0.3), T["curIn"], 0.18, 0.4); sp(glass_tap(2200), 1.5, 0.25, 0.4)
for k, p in enumerate(T["prob"]):
    sp(hop(0.22), p - 0.3, 0.12); sp(err_knock(), p, 0.55, (-0.5, 0.5, -0.5)[k]); sp(crt_buzz(0.3), p + 0.02, 0.22, (-0.5, 0.5, -0.5)[k])
sp(hop(0.3), 4.6, 0.15, 0.2); sp(glass_tap(2800), 4.95, 0.35)
sp(reverse_swell(0.4, 1500), T["wipe0"] - 0.4, 0.15)
sp(glass_sweep(T["wipe1"] - T["wipe0"] + 0.3), T["wipe0"], 0.45); sp(whoosh(1.3, 200, 3000, 0.7, 0.6), T["wipe0"], 0.3)
sp(sparkle(12, 0.7, 0.7), T["wipe1"], 0.35); sp(chime(1760, 1.5, 0.6), T["wipe1"], 0.2)
for a, b, f, g in T["sc"]: sp(paper_flick(b - a + 0.1), a, 0.4, 0.2 if g > f else -0.2)
sp(hop(0.2), 7.15, 0.12); sp(glass_tap(3100), T["heart"], 0.3, 0.3); sp(pluck(1319), T["heart"] + 0.03, 0.4, 0.3)
for t0, k in ((6.95, 0), (7.45, 1), (8.85, 2), (10.5, 3), (13.15, 4)): sp(fm_bell([2637, 2960, 2489, 2217, 2793][k], 0.5, 0.8, 3.0, 0.5), t0 + 0.05, 0.18, (-0.6, 0.6, 0.6, -0.6, 0.6)[k])
sp(hop(0.22), 8.9, 0.12); sp(glass_tap(2700), T["chip"], 0.35, 0.3)
sp(hop(0.3), 10.15, 0.12); sp(glass_tap(2400), T["btn"], 0.4); sp(two_bell(1760, 2217), T["toast"], 0.35)
sp(hop(0.25), 11.1, 0.12, -0.2); sp(glass_tap(2900), T["wa"], 0.35, -0.3); sp(two_bell(2217, 2637), T["msg1"], 0.3, -0.5)
sp(hop(0.3), 11.75, 0.12, 0.3)
sp(soft_whoosh(0.45, 3000, 500), T["pin"], 0.25); sp(felt_land(), T["pin"] + 0.3, 0.5)
sp(glass_tap(2500), T["pintap"], 0.35); sp(fm_bell(1976, 0.7, 0.8, 2.0, 0.5), T["pintap"] + 0.08, 0.25)
sp(hop(0.3), 13.9, 0.12, -0.5); sp(hop(0.3), 14.5, 0.12)
sp(glass_tap(2800), 15.5, 0.3); sp(glass_sweep(0.9), T["cmp0"], 0.3); sp(crt_buzz(0.4), 15.8, 0.2, 0.5)
sp(glass_sweep(0.9), T["cmp2"], 0.35); sp(sparkle(12, 0.6, 0.7), T["cmp3"], 0.35)
sp(hop(0.3), 17.25, 0.15, 0.4); sp(hop(0.3), 17.55, 0.15, -0.6)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.2)
sp(boom(1.4), T["drop"], 0.4); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.25)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.3)
sp(hop(0.3), T["cur0"], 0.25, 0.2); sp(glass_sweep(0.6), T["wave2_0"], 0.25, -0.2)
sp(glass_tap(2600), T["click2"], 0.35); sp(sparkle(10, 0.4, 0.7), T["click2"] + 0.02, 0.3)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(chime(2217, 1.2, 0.5), T["pill"], 0.15)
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
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/99a87947-3283-597f-b0dd-75f175ac2a05/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
