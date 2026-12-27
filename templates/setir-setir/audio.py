import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1227)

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




# =================== setir-setir: rubato tar-like plucked lute (Karplus-Strong, slides) + kamancha-like bowed lead (vibrato, formants) + soft string-machine pad, E Dorian -> G major, warm/nostalgic (NO beat) ===================
def tar(f, vel=1.0, dur=2.4, bend=0.0):  # bright metallic pluck, optional slide up into the note
    n = int(dur * SR); L = SR / f; buf_n = int(L)
    x = np.zeros(n); noise = rng.uniform(-1, 1, buf_n) * vel
    buf = lowpass(noise, 6000, 1)
    # simple KS with fractional delay via resampled pitch track
    ln = len(buf); pos = 0
    y = np.zeros(n); d = np.copy(buf)
    for i in range(n):
        j = i % ln; nj = (i + 1) % ln
        y[i] = d[j]; d[j] = 0.497 * (d[j] + d[nj]) * 1.0 + 0.003 * d[j]
    tt = np.arange(n) / SR
    if bend:  # pitch slide by time-warping
        warp = np.cumsum(1 + bend * np.exp(-tt / 0.06)) ; warp = warp / warp[-1] * (n - 1) * (1 + bend * 0.02)
        y = np.interp(np.clip(warp, 0, n - 1), np.arange(n), y)
    y = highpass(y, 120) + 0.25 * bandpass(y, 2500, 6000)
    return y * np.exp(-tt / 1.1) * np.minimum(1, tt / 0.002) * 0.6
def kamancha(f, dur, vel=1.0, slide=0.0):  # bowed lead: saw + delayed vibrato + body formants, bow swell
    n = int(dur * SR); tt = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.6 * tt) * np.clip((tt - 0.25) / 0.4, 0, 1)
    fr = f * vib * (1 - slide * np.exp(-tt / 0.09))
    ph = np.cumsum(fr) / SR
    saw = 2 * (ph % 1) - 1
    x = bandpass(saw, 500, 1500) * 0.9 + bandpass(saw, 2200, 3400) * 0.5 + lowpass(saw, 400) * 0.4
    x += bandpass(rng.standard_normal(n), 2000, 6000) * 0.04  # bow hair noise
    env = np.minimum(1, (tt / 0.18) ** 1.4) * np.minimum(1, np.maximum(0, (dur - tt) / 0.35)) * (1 + 0.12 * np.sin(np.pi * tt / dur))
    return x * env * vel * 0.5
def strings(freqs, dur, att=1.0, rel=1.4):  # string machine: detuned saws, soft lowpass, slow swell
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for d in (-0.35, 0.0, 0.4):
            ph = np.cumsum(np.full(n, f * (1 + d / 100 * 3))) / SR + rng.uniform(0, 1)
            x += 2 * (ph % 1) - 1
    env = np.minimum(1, (tt / att) ** 1.2) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    x = lowpass(x, 1600, 2) * env * (1 + 0.05 * np.sin(2 * np.pi * 0.3 * tt))
    return x / len(freqs) * 0.28
def mp(sig, t, g=1.0, pan=0.0): place(sig, max(0, t), g, pan, "music")
CH = [(0.0, 2.75, [40, 55, 59, 62, 66]), (2.75, 5.45, [36, 55, 59, 64, 67]), (5.45, 8.3, [45, 57, 61, 64, 69]), (8.3, 11.0, [38, 57, 62, 66, 69]),
      (11.0, 12.8, [40, 55, 59, 64, 67]), (12.8, 14.9, [36, 55, 60, 64, 67]), (14.9, 16.9, [45, 57, 60, 64, 67]), (16.9, 19.6, [43, 59, 62, 66, 71]),
      (19.6, 21.45, [36, 55, 62, 64, 67]), (21.45, 23.2, [38, 57, 62, 66, 69]), (23.2, 25.5, [43, 59, 62, 67, 71])]
for i, (a, b, ns) in enumerate(CH):
    st = a - (0 if a == 0 else 0.4)
    mp(strings([note(m) for m in ns[1:4]], b - a + 1.5, att=0.05 if a == 0 else 1.0), st, 0.6)
    mp(strings([note(ns[0] + 12)], b - a + 1.3, att=0.05 if a == 0 else 0.7), st, 0.45)
    mp(tar(note(ns[0] + 12), 0.8, 2.6), a + 0.02, 0.45, -0.2)
    seq = ns[1:] if i % 2 == 0 else ns[1:][::-1]
    tt0 = a + 0.06
    for k, m in enumerate(seq[:3 + (i % 2)]):
        tt0 += rng.uniform(0.06, 0.15)
        mp(tar(note(m), 0.55 + 0.05 * k, 2.2), tt0, 0.32, -0.5 + 0.3 * k)
KM = [(0.1, 71, 1.4), (1.5, 74, 0.95), (2.45, 73, 0.6), (3.0, 71, 1.6), (4.7, 67, 0.8), (5.5, 69, 1.4), (6.9, 73, 1.2), (8.2, 74, 1.8), (10.0, 78, 0.9),
      (11.0, 76, 1.6), (12.7, 72, 1.2), (14.0, 71, 0.8), (14.9, 72, 1.4), (16.3, 69, 0.7), (17.0, 74, 1.2), (18.2, 78, 1.4), (19.6, 79, 1.7), (21.3, 78, 1.0), (22.4, 74, 1.0), (23.2, 71, 2.0)]
for t0, m, d in KM: mp(kamancha(note(m), d + 0.25, 0.9, slide=0.03 if rng.random() < .5 else 0.0), t0, 0.55, 0.15)
# tar ornaments in the gaps (free, uneven)
TO = [(1.15, 78), (2.2, 76), (4.45, 74), (6.55, 76), (7.75, 78), (9.6, 81), (10.7, 79), (12.35, 79), (13.7, 76), (15.95, 76), (16.7, 78), (17.95, 81), (19.2, 83), (21.0, 81), (22.1, 79), (24.1, 83)]
for t0, m in TO: mp(tar(note(m), 0.6, 1.8, bend=0.04 if m % 2 else 0.0), t0, 0.32, 0.45)
mp(strings([note(m) for m in [55, 59, 62, 66, 71]], 2.8, 2.0, 0.4), 16.6, 0.45)   # swell into the tagline

# =================== setir-setir SFX: mechanical key clicks (irregular typing), Enter thock + spring ping, spark swish, paper-unfold crinkle + glass ping (section builds), camera shutter + film advance (gallery), soft wood click, felt tap, polaroid-eject whirr + bell (booking), singing-bowl ting (message), cork tok (pin) ===================
def keyclk():
    n = int(0.05 * SR); tt = np.arange(n) / SR
    c = bandpass(rng.standard_normal(n), 2500, 8000) * np.exp(-tt / 0.003)
    b = np.sin(2 * np.pi * rng.uniform(320, 520) * tt) * np.exp(-tt / 0.009) * 0.6
    return (c + b) * 0.9
def enter_key():
    out = np.zeros(int(0.5 * SR)); a = thock() * 1.3; out[:len(a)] += a
    k = keyclk(); out[:len(k)] += k
    n = int(0.4 * SR); tt = np.arange(n) / SR; sp_ = np.sin(2 * np.pi * 2800 * tt * (1 - 0.1 * tt)) * np.exp(-tt / 0.09) * 0.12
    out[int(0.01 * SR):int(0.01 * SR) + n] += sp_
    return out
def crinkle(dur=0.6):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 1500, 7000) * (rng.random(n) < 0.05) * 2.5
    x += bandpass(rng.standard_normal(n), 400, 2000) * 0.25
    return x * np.sin(np.pi * tt / dur) ** 0.7 * 0.5
def shutter():
    out = np.zeros(int(0.35 * SR))
    for dt, f, a in ((0.0, 1800, 1.0), (0.085, 1300, 0.8)):
        n = int(0.05 * SR); tt = np.arange(n) / SR
        c = bandpass(rng.standard_normal(n), f, f * 4) * np.exp(-tt / 0.006) + np.sin(2 * np.pi * f / 3 * tt) * np.exp(-tt / 0.01) * 0.5
        j = int(dt * SR); out[j:j + n] += c * a
    n = int(0.09 * SR); tt = np.arange(n) / SR; out[int(0.01 * SR):int(0.01 * SR) + n] += bandpass(rng.standard_normal(n), 3000, 9000) * np.exp(-tt / 0.03) * 0.3
    return out
def film_advance(dur=0.3):
    n = int(dur * SR); out = np.zeros(n); tq = 0.0
    while tq < dur - 0.03:
        c = tick(rng.uniform(1400, 2200), 0.02, 0.6); j = int(tq * SR); out[j:j + len(c)] += c[:n - j]; tq += rng.uniform(0.022, 0.04)
    return out * 0.7
def woodclk():
    n = int(0.12 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 820 * tt) * np.exp(-tt / 0.02) + 0.4 * np.sin(2 * np.pi * 2150 * tt) * np.exp(-tt / 0.01)) * 0.6
def whirr(dur=0.45):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 300 + 500 * np.minimum(1, tt / 0.15)
    s = signal.square(2 * np.pi * np.cumsum(f) / SR, 0.4) * 0.3 + bandpass(rng.standard_normal(n), 800, 3000) * 0.4
    return lowpass(s, 3500) * np.sin(np.pi * tt / dur) ** 0.5 * 0.4
def bowl(f=880, dur=2.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * m * tt + m) * np.exp(-tt / d) for m, a, d in ((1, 1, 1.2), (2.71, .45, .6), (5.12, .2, .3))) * np.minimum(1, tt / 0.003) * 0.35
def cork():
    n = int(0.15 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * (240 + 200 * np.exp(-tt / 0.01)) * tt) * np.exp(-tt / 0.03) + lowpass(rng.standard_normal(n), 2000) * np.exp(-tt / 0.005) * 0.4) * 0.8
sp(tar(note(76), 0.9, 1.5), 0.0, 0.3, 0.3)
sp(hop(0.3), T["curIn"], 0.15, 0.4)
for k in range(4):
    sp(tick(3000, 0.03, 0.6), T["lst"][k] - 0.4, 0.15, -0.5)
    for kt in T["keys"][k]: sp(keyclk(), kt, rng.uniform(0.18, 0.32), -0.55 + rng.uniform(-0.1, 0.1))
    e = T["enter"][k]; sp(enter_key(), e, 0.45, -0.5)
    sp(swipe(T["fly"], 900, 5000, 0.8), e + 0.02, 0.25, 0.0)
    sp(crinkle(T["build"]), e + T["fly"], 0.45, 0.45); sp(glass([2637, 2960, 3136, 3520][k], 0.5), e + T["fly"], 0.35, 0.45); sp(sparkle(6, 0.3, 0.5), e + T["fly"] + 0.3, 0.15, 0.45)
for a, b, f, g in T["sc"]: sp(cloth(b - a + 0.1) if 'cloth' in dir() else soft_whoosh(b - a, 600, 1800), a, 0.3, 0.4)
sp(soft_whoosh(0.7, 300, 1500), T["mv0"], 0.3)
sp(woodclk(), T["gal"], 0.4); sp(shutter(), T["gal"] + 0.03, 0.6); sp(film_advance(0.3), T["gal"] + 0.25, 0.35, 0.3); sp(soft_whoosh(0.3, 2500, 600), T["galOut"], 0.2)
sp(woodclk(), T["pk"], 0.5); sp(tar(note(83), 0.6, 1.0), T["pk"] + 0.02, 0.25, 0.4)
sp(tap(220, 0.14), T["day"], 0.6); sp(woodclk(), T["btn"], 0.45); sp(whirr(0.45), T["btn"] + 0.05, 0.4); sp(chime(1568, 1.2, 0.9), T["btn"] + 0.35, 0.3); sp(sparkle(8, 0.3, 0.5), T["toast"], 0.2)
sp(bowl(1175, 1.8), T["n1"], 0.35, -0.3)
sp(soft_whoosh(0.35, 2000, 500), T["pin"] - 0.05, 0.2); sp(cork(), T["pin"] + 0.35, 0.6); sp(woodclk(), T["ptap"], 0.35)
sp(shimmer_up(0.8), T["twave"], 0.25); sp(sparkle(12, 0.6, 0.7), T["glint"], 0.3); sp(hop(0.3), 18.3, 0.12, 0.6)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.18)
sp(boom(1.4), T["drop"], 0.35); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.25)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.28)
sp(hop(0.3), T["cur0"], 0.25, 0.2); sp(shimmer_up(0.5), T["wave2_0"], 0.25, -0.2)
sp(woodclk(), T["click2"], 0.5); sp(sparkle(10, 0.4, 0.7), T["click2"] + 0.02, 0.3)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(tar(note(83), 0.8, 2.0), T["pill"], 0.3)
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
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/66911785-9b28-5bca-a7b8-54dddd9fb8e4/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
