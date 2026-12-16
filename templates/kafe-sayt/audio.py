import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(91)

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



# =================== kafe-sayt: free-tempo warm café piano + pads in Eb major (NO beat) ===================
def piano(f, vel=1.0, dur=2.6):  # soft felt piano: inharmonic partials, hammer felt thump, gentle decay
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for k, a in enumerate([1.0, .45, .22, .12, .07, .04]):
        fk = f * (k + 1) * (1 + 0.0004 * (k + 1) ** 2)
        if fk > 9000: break
        x += a * np.sin(2 * np.pi * fk * tt) * np.exp(-tt * (0.9 + k * 0.9) * (f / 440) ** 0.3)
    x *= np.minimum(1, tt / 0.006)
    x += lowpass(rng.standard_normal(n), 900, 2) * np.exp(-tt / 0.012) * 0.25
    x = lowpass(x, 2200 + 2500 * vel, 2)
    return x * vel * np.minimum(1, (dur - tt) / 0.3)
def pad(freqs, dur, att=0.9, rel=1.2, bright=1500):  # warm detuned pad, slow swell
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for d in (-0.15, 0.0, 0.17):
            ph = rng.uniform(0, 6.28); ff = f * 2 ** (d / 12)
            x += (np.sin(2 * np.pi * ff * tt + ph) + 0.3 * np.sin(4 * np.pi * ff * tt + ph) + 0.12 * np.sin(6 * np.pi * ff * tt)) / 3
    x = lowpass(x, bright, 2)
    env = np.minimum(1, tt / att) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return x * env / max(1, len(freqs)) * 0.9
def strings(freqs, dur, att=1.2, rel=1.0):  # bowed ensemble with vibrato
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for d in (-0.08, 0.09):
            vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * tt + rng.uniform(0, 6))
            ph = 2 * np.pi * np.cumsum(f * 2 ** (d / 12) * vib) / SR
            x += signal.sawtooth(ph) * 0.5
    x = lowpass(x, 2600, 2)
    return x * np.minimum(1, tt / att) * np.minimum(1, np.maximum(0, (dur - tt) / rel)) / len(freqs)
def mp(sig, t, g=1.0, pan=0.0): place(sig, t, g, pan, "music")
def roll(notes, t, vel=0.7, sp_=0.045, dur=3.0, pan=0.0):
    for j, m in enumerate(notes): mp(piano(note(m), vel * (0.85 if j else 1.0), dur), t + j * sp_, 0.55, pan + (j - len(notes) / 2) * 0.06)
CH = [(0.0, 2.7, [51, 58, 63, 67, 74]), (2.7, 4.75, [48, 55, 63, 67, 70]), (4.75, 6.45, [44, 56, 60, 63, 67]), (6.45, 8.35, [46, 58, 62, 65, 68]),
      (8.35, 10.05, [43, 55, 63, 67, 70]), (10.05, 12.45, [44, 56, 60, 63, 68]), (12.45, 15.0, [41, 56, 60, 63, 65]), (15.0, 16.3, [44, 56, 60, 63, 67]),
      (16.3, 18.0, [46, 58, 62, 65, 70]), (18.0, 20.0, [39, 51, 58, 63, 67, 70]), (20.0, 22.0, [44, 51, 60, 63, 67]), (22.0, 24.5, [39, 51, 58, 63, 67, 70])]
for a, b, ns in CH:
    mp(pad([note(m) for m in ns], b - a + 1.2, att=0.6 if a else 0.05, rel=1.0, bright=1300 if a < 18 else 1900), a - (0 if a == 0 else 0.25), 0.55)
    mp(pad([note(ns[0] - 12)], b - a + 1.0, att=0.5 if a else 0.05, rel=0.9, bright=400), a - (0 if a == 0 else 0.2), 0.5)
ROLLS = [(0.0, [51, 58, 63, 67]), (2.78, [48, 55, 63, 67]), (4.8, [44, 56, 60, 63]), (6.5, [46, 58, 62, 65]), (8.4, [43, 55, 63, 67]),
         (10.1, [44, 56, 60, 63]), (12.5, [41, 56, 60, 63]), (15.05, [44, 56, 60, 63]), (16.35, [46, 58, 62, 65]), (18.0, [39, 51, 58, 63, 67]),
         (20.0, [44, 51, 60, 63]), (22.0, [39, 51, 58, 63])]
for t0, ns in ROLLS: roll(ns, t0, 0.55, 0.05 if t0 else 0.03)
MEL = [(0.08, 79, .8), (0.72, 82, .7), (1.32, 87, .85), (2.02, 86, .6), (2.45, 84, .55), (3.05, 79, .7), (3.62, 84, .7), (4.22, 82, .6),
       (5.02, 80, .7), (5.38, 84, .65), (5.95, 87, .75), (6.78, 86, .7), (7.27, 82, .65), (7.72, 77, .55), (8.6, 79, .7), (9.3, 91, .85), (9.62, 87, .6),
       (10.82, 84, .7), (11.57, 87, .8), (12.02, 86, .55), (13.02, 80, .7), (13.24, 84, .6), (13.92, 89, .75), (14.4, 87, .6),
       (15.32, 84, .7), (15.82, 87, .7), (16.32, 91, .8), (16.62, 89, .6), (18.02, 87, .9), (18.06, 94, .7), (18.52, 91, .8), (19.2, 89, .6), (19.55, 87, .6),
       (20.3, 84, .6), (20.92, 87, .75), (21.42, 86, .6), (21.75, 91, .65), (22.05, 87, .7), (22.8, 91, .6)]
for t0, m, v in MEL: mp(piano(note(m), v, 3.0), t0, 0.7, 0.15)
mp(strings([note(m) for m in [55, 63, 67, 70]], 2.2, 0.9, 0.8), 8.2, 0.32)
mp(strings([note(m) for m in [58, 62, 65, 70]], 1.2, 1.0, 0.3), 16.9, 0.3)
mp(strings([note(m) for m in [51, 58, 63, 67, 70]], 4.2, 0.15, 1.6), 18.0, 0.42)
mp(strings([note(m) for m in [51, 58, 63, 67]], 2.6, 0.8, 2.0), 21.6, 0.3)

# =================== kafe-sayt SFX: soft UI / paper / chimes ===================
def slot_in(seed):  # wireframe block slides in and settles: airy swish + soft felt landing (noise, no pitch drop)
    r = np.random.default_rng(seed); n = int(0.45 * SR); tt = np.arange(n) / SR
    sw = bandpass(r.standard_normal(n), 1200, 6000) * np.exp(-((tt - 0.09) / 0.05) ** 2) * 0.5
    land = lowpass(r.standard_normal(n), 380, 2) * np.exp(-np.maximum(0, tt - 0.12) / 0.03) * (tt > 0.12) * 1.6
    cl = bandpass(r.standard_normal(n), 2500, 7000) * np.exp(-np.maximum(0, tt - 0.12) / 0.004) * (tt > 0.12) * 0.5
    return sw + land + cl
def ui_click(f=2400):
    n = int(0.06 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) * 0.4 + bandpass(rng.standard_normal(n), 2000, 8000) * 0.6) * np.exp(-tt / 0.006)
def tag_ping(f):  # callout label appears: tiny glassy ping
    return fm_bell(f, 0.5, 0.8, 3.0, 0.5)
def notif(f1, f2):  # notification chime: two soft sine bells
    out = np.zeros(int(1.1 * SR)); a = fm_bell(f1, 0.8, 0.6, 1.0, 0.8); b = fm_bell(f2, 0.9, 0.6, 1.0, 0.8)
    out[:len(a)] += a; i = int(0.11 * SR); out[i:i + len(b)] += b[:len(out) - i]; return out
def msg_sent():  # short upward air swish
    n = int(0.25 * SR); tt = np.arange(n) / SR
    return bandpass(rng.standard_normal(n), 1500, 7000) * np.sin(np.pi * tt / 0.25) ** 2 * (0.4 + tt / 0.25) * 0.6
def air_whoosh(dur=0.9):
    return whoosh(dur, 200, 2500, 0.7, 0.5)
# ---- timeline
sp(air_whoosh(0.5), 0.0, 0.35); sp(chime(1568, 1.2, 0.5), 0.05, 0.15, 0.3)
sp(hop(0.3), T["curIn"], 0.18, 0.4); sp(ui_click(1900), 1.5, 0.25, 0.4)
sp(reverse_swell(0.45, 1500), 2.1, 0.25); sp(soft_whoosh(0.5, 2500, 400), 2.15, 0.25)
for k, f in enumerate(T["fill"]):
    sp(hop(0.2), f - 0.26, 0.12, 0.2); sp(slot_in(10 + k), f - 0.12, 0.6, (k % 2 - 0.5) * 0.5); sp(ui_click(2200 + 150 * k), f, 0.3)
    sp(tag_ping([2637, 2349, 3136, 2794, 3520, 3136][k]), f + 0.1, 0.18, (-0.6, 0.6)[[0, 1, 0, 1, 0, 1][k]] * 0.8)
sp(hop(0.3), 7.5, 0.15, 0.4)
sp(shimmer_up(T["wave1"] - T["wave0"] + 0.2), T["wave0"], 0.3); sp(air_whoosh(0.9), T["wave0"], 0.3)
sp(sparkle(10, 0.6, 0.7), T["wave1"], 0.3)
sp(hop(0.3), 10.4, 0.15); sp(ui_click(2000), T["size"], 0.35, -0.2)
sp(hop(0.3), 11.2, 0.15); sp(ui_click(2600), T["btn"], 0.4); sp(notif(1319, 1976), T["toast"], 0.35)
sp(hop(0.3), 11.7, 0.15, 0.3); sp(hop(0.3), 12.6, 0.15)
sp(ui_click(2300), T["wa"], 0.35, -0.2); sp(msg_sent(), T["msg1"] - 0.05, 0.4, -0.5); sp(notif(1760, 2349), T["msg2"], 0.3, -0.5)
sp(air_whoosh(1.0), T["morph"], 0.4); sp(pad([note(39)], 1.2, 0.4, 0.6, 300), T["morph"], 0.6)
sp(hop(0.4), 15.8, 0.15, -0.2); sp(ui_click(2400), T["dtap"], 0.4, -0.4); sp(notif(1568, 2093), T["dtap"] + 0.08, 0.3, -0.4)
sp(hop(0.3), 16.45, 0.15, -0.5); sp(hop(0.3), 17.45, 0.15, -0.6)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.2)
sp(boom(1.4), T["drop"], 0.45); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.2)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.35)
sp(hop(0.3), T["cur0"], 0.25, 0.2); sp(shimmer_up(0.6), T["wave2_0"], 0.18, -0.2)
sp(ui_click(2600), T["click2"], 0.35); sp(sparkle(10, 0.4, 0.7), T["click2"] + 0.02, 0.3)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(chime(2093, 1.2, 0.5), T["pill"], 0.15)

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
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/7350b07a-6f08-53b7-855d-fc84f94d414f/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
