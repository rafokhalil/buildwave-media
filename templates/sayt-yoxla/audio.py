import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1218)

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



# =================== sayt-yoxla: rubato felt piano + warm analog pad + breathy flute, Eb major, warm & dreamy (NO beat) ===================
def piano(f, vel=1.0, dur=2.6):  # soft felt piano: muted hammer, inharmonic partials, warm decay
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.45), (3, 0.18), (4, 0.08), (5, 0.04)):
        fk = f * k * (1 + 0.0004 * k * k)
        x += a * np.sin(2 * np.pi * fk * tt) * np.exp(-tt / (1.4 / (1 + 0.6 * (k - 1))))
    x = lowpass(x, 1800 + 1200 * vel, 2)
    felt = lowpass(rng.standard_normal(n), 900) * np.exp(-tt / 0.008) * 0.15
    x = (x + felt) * np.minimum(1, tt / 0.004) * np.minimum(1, (dur - tt) / 0.4)
    return x * vel * 0.55
def pad(freqs, dur, att=1.2, rel=1.5, bright=1300):  # warm analog pad: detuned saws, slow filter swell
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for d in (-0.12, 0.0, 0.13):
            x += signal.sawtooth(2 * np.pi * np.cumsum(np.full(n, f * 2 ** (d / 12))) / SR + rng.uniform(0, 6)) * 0.35
    x = lowpass(x, bright, 2)
    env = np.minimum(1, (tt / att) ** 1.3) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return x * env / len(freqs)
def flute(f, dur, vel=1.0):  # breathy flute-ish lead: sine + 2nd harmonic + breath noise, slow vibrato
    n = int(dur * SR); tt = np.arange(n) / SR
    v = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * tt) * np.minimum(1, tt / 0.4)
    ph = 2 * np.pi * np.cumsum(f * v) / SR
    x = np.sin(ph) + 0.18 * np.sin(2 * ph) + bandpass(rng.standard_normal(n), f * 0.8, f * 3) * 0.12
    env = np.minimum(1, tt / 0.12) * np.minimum(1, np.maximum(0, (dur - tt) / 0.35))
    return x * env * vel * 0.4
def mp(sig, t, g=1.0, pan=0.0): place(sig, max(0, t), g, pan, "music")
# Eb major: Eb – Cm7 – Abmaj7 – Bb – Gm – Ab – Fm9 – Bbsus … following the checklist steps
CH = [(0.0, 2.75, [39, 55, 58, 63, 67]), (2.75, 4.75, [36, 55, 58, 63, 70]), (4.75, 8.0, [44, 55, 60, 63, 67]), (8.0, 11.5, [46, 53, 58, 62, 65]),
      (11.5, 13.75, [43, 55, 58, 62, 67]), (13.75, 16.1, [44, 56, 60, 63, 68]), (16.1, 18.0, [41, 56, 60, 63, 67]), (18.0, 20.0, [39, 55, 58, 63, 70]),
      (20.0, 22.0, [44, 55, 60, 63, 67]), (22.0, 24.5, [46, 53, 58, 63, 65])]
for i, (a, b, ns) in enumerate(CH):
    st = a - (0 if a == 0 else 0.3)
    mp(pad([note(m) for m in ns[1:]], b - a + 1.5, att=0.05 if a == 0 else 0.9, rel=1.2, bright=1100 if a < 16 else 2200), st, 0.5)
    mp(pad([note(ns[0])], b - a + 1.3, att=0.05 if a == 0 else 0.6, rel=1.0, bright=380), st, 0.5)
    # rolled piano chord (rubato spread)
    for k, m in enumerate([ns[0] + 12] + ns[1:4]):
        mp(piano(note(m), 0.55, 2.8), a + 0.02 + k * rng.uniform(0.04, 0.09), 0.45, -0.3 + 0.2 * k)
# rubato piano melody (free onsets, no grid)
MEL = [(0.05, 79, .8), (0.55, 82, .6), (1.1, 87, .75), (1.9, 86, .55), (2.4, 84, .5), (3.0, 82, .7), (3.6, 79, .55), (4.3, 77, .5),
       (5.0, 75, .6), (5.35, 79, .55), (5.75, 84, .7), (6.5, 82, .6), (7.15, 79, .5), (8.1, 77, .65), (8.55, 82, .6), (9.3, 86, .7), (10.2, 84, .55),
       (10.75, 89, .7), (11.6, 86, .6), (12.2, 82, .5), (12.85, 84, .55), (13.8, 80, .6), (14.3, 84, .6), (15.0, 87, .65), (15.6, 84, .5),
       (16.2, 87, .7), (16.6, 89, .7), (17.05, 91, .8), (18.02, 94, .85), (18.03, 87, .6), (18.7, 91, .7), (19.4, 89, .55), (20.0, 87, .6),
       (20.7, 86, .55), (21.3, 84, .6), (22.0, 82, .65), (22.8, 79, .5)]
for t0, m, v in MEL: mp(piano(note(m), v, 2.6), t0, 0.75, 0.15 * np.sin(t0 * 1.3))
# breathy flute phrases floating over a few sections
for t0, m, d in ((2.8, 82, 1.6), (4.8, 84, 1.2), (6.1, 86, 1.5), (11.55, 86, 1.0), (12.6, 87, 1.1), (14.0, 89, 1.6), (18.05, 87, 1.4), (19.5, 91, 1.8)):
    mp(flute(note(m), d, 0.8), t0, 0.35, 0.3)
# cinematic swell into the tagline
mp(pad([note(m) for m in [51, 58, 63, 67, 70, 75]], 2.2, 1.9, 0.2, 3400), 16.0, 0.45)

# =================== sayt-yoxla SFX: pen check-marks, lime-line brush reveals, soft plastic UI presses, harp gliss ===================
def pen_check():  # felt-tip pen: short down-stroke + longer up-stroke scratch
    out = np.zeros(int(0.3 * SR))
    for st, d, lo, hi in ((0.0, 0.05, 1800, 5000), (0.06, 0.13, 2500, 7000)):
        n = int(d * SR); tt = np.arange(n) / SR
        x = bandpass(rng.standard_normal(n), lo, hi) * (0.7 + 0.3 * (rng.random(n) < 0.4)) * np.sin(np.pi * tt / d) ** 0.7
        j = int(st * SR); out[j:j + n] += x
    return out * 0.7
def brush(dur):  # soft brush stroke on paper with a gentle rising airy tone (the lime line wipes)
    n = int(dur * SR); tt = np.arange(n) / SR
    x = svf_band(rng.standard_normal(n), np.geomspace(700, 3500, n), 0.9); x /= np.max(np.abs(x)) + 1e-9
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(660, 1320, n)) / SR) * 0.25
    return (x * 0.7 + tone) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.3 * 0.6
def press():  # soft rubbery button press
    n = int(0.12 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 320 * tt) * np.exp(-tt / 0.02) * 0.6 + bandpass(rng.standard_normal(n), 600, 2400) * np.exp(-tt / 0.005) * 0.6)
def vib(f, dur=1.6):  # vibraphone-like: sine + 4th partial, slow tremolo
    n = int(dur * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 4 * tt) * np.exp(-tt / 0.1)) * np.exp(-tt / 0.7) * (1 + 0.25 * np.sin(2 * np.pi * 5.5 * tt))
    return x * np.minimum(1, tt / 0.002) * 0.5
def kal(f):  # kalimba tine
    n = int(0.9 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt / 0.05)) * np.exp(-tt / 0.3) * np.minimum(1, tt / 0.001) * 0.5
def harp_gliss(notes, span=0.6):
    out = np.zeros(int((span + 1.0) * SR))
    for k, m in enumerate(notes):
        n = int(0.9 * SR); tt = np.arange(n) / SR
        s = sum(a * np.sin(2 * np.pi * note(m) * h * tt) * np.exp(-tt / (0.4 / h)) for h, a in ((1, 1), (2, .35), (3, .15))) * np.minimum(1, tt / 0.002)
        j = int(k * span / len(notes) * SR); out[j:j + n] += s[:len(out) - j] * 0.35
    return out
def wood_thunk():
    n = int(0.25 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * 240 * tt) * np.exp(-tt / 0.03) + bandpass(rng.standard_normal(n), 400, 1600) * np.exp(-tt / 0.01) * 0.5
def ratchet(k=5, span=0.22):  # a short wrench ratchet flourish (one burst, not a pattern)
    out = np.zeros(int((span + 0.1) * SR))
    for i in range(k):
        c = tick(rng.uniform(2200, 3000), 0.02, 0.8); j = int((span * (i / k) ** 0.8) * SR); out[j:j + len(c)] += c
    return out
def air(dur, up=True):
    return whoosh(dur, 300 if up else 2500, 2500 if up else 300, 0.6, 0.5)
sp(piano(note(87), 0.6, 1.0), 0.0, 0.0)
sp(press(), 0.02, 0.2); sp(hop(0.3), T["curIn"], 0.15, 0.4)
for k, tk in enumerate(T["tick"]):
    sp(hop(0.25), tk - 0.4, 0.1, -0.4); sp(press(), tk, 0.4, -0.6); sp(pen_check(), tk + 0.03, 0.5, -0.6); sp(kal(note(82 + (0, 2, 4, 5, 7)[k])), tk + 0.06, 0.3, -0.5)
for a, b in T["rev"]: sp(brush(b - a + 0.25), a - 0.05, 0.45, 0.1); sp(sparkle(6, 0.25, 0.5), b, 0.2, 0.2)
sp(press(), 3.9, 0.3, 0.1)
for a, b, f, g in T["sc"]: sp(air(b - a + 0.15, g < f), a, 0.3, 0.0)
sp(press(), T["svc"], 0.35); sp(ratchet(), T["svc"] + 0.05, 0.3, 0.2)
sp(press(), T["day"], 0.35); sp(press(), T["time"], 0.35, 0.1); sp(press(), T["btn"], 0.4)
sp(vib(note(82)), T["toast"], 0.3); sp(vib(note(89)), T["toast"] + 0.14, 0.3)
sp(press(), T["wa"], 0.35, -0.2); [sp(kal(note(m)), T["msg1"] + d, 0.3, 0.5) for m, d in ((87, 0), (91, 0.09), (94, 0.18))]
sp(soft_whoosh(0.45, 3000, 500), T["pin"], 0.22); sp(wood_thunk(), T["pin"] + 0.3, 0.5)
sp(press(), T["pintap"], 0.35); sp(vib(note(87), 1.2), T["pintap"] + 0.08, 0.25)
sp(harp_gliss([63, 67, 70, 75, 79, 82, 87, 91], 0.6), T["allok"], 0.55); sp(sparkle(12, 0.6, 0.7), T["allok"] + 0.75, 0.3)
for tf in (3.35, 6.0, 9.35, 14.85): sp(swipe(0.14, 2500, 7000, 0.6), tf, 0.12, 0.6)
sp(hop(0.3), 17.55, 0.15, -0.6)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.18)
sp(boom(1.4), T["drop"], 0.4); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.25)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.3)
sp(hop(0.3), T["cur0"], 0.25, 0.2); sp(brush(0.6), T["wave2_0"], 0.3, -0.2)
sp(press(), T["click2"], 0.35); sp(sparkle(10, 0.4, 0.7), T["click2"] + 0.02, 0.3)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(vib(note(94), 1.2), T["pill"], 0.2)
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
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/41874669-7589-5be2-bc54-8232c513c407/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
