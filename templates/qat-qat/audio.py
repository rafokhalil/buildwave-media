import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1228)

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




# =================== qat-qat: rubato soft flue-pipe organ pads (additive sines, slow swell) + koto-like bright plucks + breathy ocarina melody, Ab major (Db/Fm colour), cozy/homely evening (NO beat) ===================
def koto(f, vel=1.0, dur=1.8):
    n = int(dur * SR); ln = max(2, int(SR / f)); d = rng.uniform(-1, 1, ln) * vel; y = np.zeros(n)
    for i in range(n):
        j = i % ln; y[i] = d[j]; d[j] = 0.5 * (d[j] + d[(i + 1) % ln]) * 0.996
    tt = np.arange(n) / SR
    return highpass(y, 180) * np.exp(-tt / 0.7) * 0.7
def organ(freqs, dur, att=1.2, rel=1.5):
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for h, a in ((1, 1.0), (2, 0.45), (3, 0.18), (4, 0.12), (0.5, 0.3)):
            x += a * np.sin(2 * np.pi * f * h * tt * (1 + 0.0007 * np.sin(2 * np.pi * 0.23 * tt)) + rng.uniform(0, 6))
        x += 0.02 * bandpass(rng.standard_normal(n), f * 2, f * 6)
    env = np.minimum(1, (tt / att) ** 1.5) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return x * env / len(freqs) * 0.3
def ocarina(f, dur, vel=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 4.8 * tt) * np.clip((tt - 0.3) / 0.4, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    x = np.sin(ph) + 0.08 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph) + 0.12 * bandpass(rng.standard_normal(n), f * 0.8, f * 3)
    env = np.minimum(1, tt / 0.09) * np.minimum(1, np.maximum(0, (dur - tt) / 0.3))
    return x * env * vel * 0.4
def mp(sig, t, g=1.0, pan=0.0): place(sig, max(0, t), g, pan, "music")
# Ab major: Ab Db Fm Eb, Bbm, Gb (bVII colour), Ab
CH = [(0.0, 2.75, [44, 60, 63, 68]), (2.75, 5.45, [49, 61, 65, 68]), (5.45, 8.3, [41, 60, 65, 68]), (8.3, 11.0, [51, 58, 63, 67]),
      (11.0, 12.8, [46, 61, 65, 70]), (12.8, 14.9, [49, 60, 65, 68]), (14.9, 16.9, [42, 61, 66, 70]), (16.9, 19.6, [51, 63, 67, 70]),
      (19.6, 21.45, [44, 63, 68, 72]), (21.45, 23.2, [49, 65, 68, 72]), (23.2, 25.5, [44, 60, 63, 68])]
for i, (a, b, ns) in enumerate(CH):
    st = a - (0 if a == 0 else 0.5)
    mp(organ([note(m) for m in ns[1:]], b - a + 1.6, att=0.04 if a == 0 else 1.1), st, 0.55, 0.1 * (-1) ** i)
    mp(organ([note(ns[0])], b - a + 1.4, att=0.04 if a == 0 else 0.8), st, 0.4)
    tt0 = a + 0.05
    for k, m in enumerate(ns[1:] + [ns[1] + 12]):
        tt0 += rng.uniform(0.07, 0.18); mp(koto(note(m + 12), 0.7, 1.6), tt0, 0.3, -0.4 + 0.25 * k)
OC = [(0.15, 75, 1.2), (1.4, 77, 0.6), (2.0, 80, 1.3), (3.6, 77, 0.8), (4.5, 73, 1.4), (6.1, 72, 0.7), (6.8, 73, 0.5), (7.4, 75, 1.6), (9.2, 70, 0.8),
      (10.0, 75, 1.4), (11.6, 77, 1.0), (12.8, 80, 1.4), (14.4, 77, 0.6), (15.0, 78, 1.5), (16.6, 75, 0.6), (17.2, 79, 1.6), (19.0, 80, 0.6), (19.7, 84, 1.6), (21.5, 80, 1.0), (22.6, 77, 0.6), (23.2, 80, 2.0)]
for t0, m, d in OC: mp(ocarina(note(m), d + 0.2, 0.9), t0, 0.5, 0.15)
KO = [(1.05, 87), (3.2, 85), (5.1, 84), (7.0, 87), (8.9, 89), (10.6, 87), (12.3, 92), (14.1, 89), (16.2, 87), (18.4, 92), (21.0, 91), (24.0, 92)]
for t0, m in KO: mp(koto(note(m), 0.55, 1.4), t0, 0.25, 0.45)
mp(organ([note(m) for m in [51, 63, 67, 70, 75]], 3.0, 2.2, 0.4), 16.4, 0.45)   # swell into the tagline
# =================== qat-qat SFX: light-switch toggles, soft fabric whooshes, wooden creak + knock on builds, cloth 'fwip' + glass ting (swatches), cabinet door close + small bell (order), ocarina two-note message, felt thud (pin) ===================
def switch():
    n = int(0.09 * SR); tt = np.arange(n) / SR
    a = bandpass(rng.standard_normal(n), 2500, 7000) * np.exp(-tt / 0.004)
    b = np.zeros(n); k = int(0.028 * SR); b[k:] = bandpass(rng.standard_normal(n - k), 900, 3500) * np.exp(-tt[:n - k] / 0.008)
    return a * 0.8 + b * 0.6 + np.sin(2 * np.pi * 1900 * tt) * np.exp(-tt / 0.01) * 0.3
def creak(dur=0.35):
    n = int(dur * SR); tt = np.arange(n) / SR; f = 180 + 60 * np.sin(np.pi * tt / dur)
    pulses = (np.sin(2 * np.pi * np.cumsum(f) / SR) > 0.97).astype(float)
    return bandpass(pulses, 300, 2500) * np.sin(np.pi * tt / dur) * 0.9
def knock(f=240):
    n = int(0.25 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.7 * tt)) * np.exp(-tt / 0.035) + bandpass(rng.standard_normal(n), 800, 3000) * np.exp(-tt / 0.006) * 0.5
def fwip(dur=0.25):
    n = int(dur * SR); tt = np.arange(n) / SR
    return bandpass(rng.standard_normal(n), 700, 4000) * np.sin(np.pi * tt / dur) ** 2 * 0.8
def door():
    n = int(0.5 * SR); tt = np.arange(n) / SR
    return lowpass(rng.standard_normal(n), 400) * np.exp(-tt / 0.06) * 1.5 + np.sin(2 * np.pi * 95 * tt) * np.exp(-tt / 0.09) + knock(380)[:n] * 0.4 if n <= len(knock(380)) else lowpass(rng.standard_normal(n), 400) * np.exp(-tt / 0.06) * 1.5 + np.sin(2 * np.pi * 95 * tt) * np.exp(-tt / 0.09)
def felt():
    n = int(0.3 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * 120 * tt * (1 - 0.3 * tt)) * np.exp(-tt / 0.05) + lowpass(rng.standard_normal(n), 900) * np.exp(-tt / 0.02) * 0.6
sp(hop(0.3), T["curIn"], 0.15, 0.4)
for k in range(4):
    sp(fwip(0.2), T["lst"][k], 0.12, -0.5)
    e = T["enter"][k]; sp(switch(), e, 0.55, -0.5)
    sp(swipe(T["fly"], 900, 5000, 0.8), e + 0.02, 0.22, 0.0)
    sp(creak(0.35), e + T["fly"], 0.3, 0.45); sp(knock([210, 240, 270, 300][k]), e + T["fly"] + 0.15, 0.45, 0.45); sp(glass([2093, 2349, 2637, 3136][k], 0.5), e + T["fly"] + 0.2, 0.25, 0.45)
for a, b, f, g in T["sc"]: sp(soft_whoosh(b - a, 500, 1600), a, 0.3, 0.4)
sp(soft_whoosh(0.7, 300, 1500), T["mv0"], 0.3)
sp(fwip(0.3), T["gal"], 0.5); sp(glass(2794, 0.6), T["gal"] + 0.05, 0.3); sp(fwip(0.3), T["galOut"], 0.5); sp(glass(3136, 0.6), T["galOut"] + 0.05, 0.3)
sp(knock(260), T["pk"], 0.5); sp(koto(note(87), 0.6, 1.0), T["pk"] + 0.02, 0.25, 0.4)
sp(knock(320), T["day"], 0.45); sp(switch(), T["btn"], 0.4); sp(door(), T["btn"] + 0.05, 0.45); sp(chime(1661, 1.2, 0.9), T["btn"] + 0.3, 0.3); sp(sparkle(8, 0.3, 0.5), T["toast"], 0.2)
sp(ocarina(note(84), 0.25), T["n1"], 0.35, -0.3); sp(ocarina(note(89), 0.5), T["n1"] + 0.18, 0.35, -0.3)
sp(soft_whoosh(0.35, 2000, 500), T["pin"] - 0.05, 0.2); sp(felt(), T["pin"] + 0.35, 0.7); sp(knock(300), T["ptap"], 0.3)
sp(shimmer_up(0.8), T["twave"], 0.25); sp(sparkle(12, 0.6, 0.7), T["glint"], 0.3); sp(hop(0.3), 18.3, 0.12, 0.6)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.18)
sp(boom(1.4), T["drop"], 0.35); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.25)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.28)
sp(hop(0.3), T["cur0"], 0.25, 0.2); sp(shimmer_up(0.5), T["wave2_0"], 0.25, -0.2)
sp(switch(), T["click2"], 0.5); sp(sparkle(10, 0.4, 0.7), T["click2"] + 0.02, 0.3)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(koto(note(92), 0.8, 2.0), T["pill"], 0.3)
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
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/22304e89-9b2c-51e0-8d7c-dc87571cc226/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
