import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1222)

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



# =================== ekran-ekran: rubato nylon guitar (Karplus-Strong) + soft clarinet + bowed-glass pads, F major, cozy/airy (NO beat) ===================
def guitar(f, vel=1.0, dur=2.4):  # plucked nylon string via Karplus-Strong, warm and soft
    n = int(dur * SR); p = max(2, int(SR / f)); buf = lowpass(rng.uniform(-1, 1, p), 2500 + 2000 * vel, 1); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = 0.4985 * (buf[i % p] + buf[(i + 1) % p])
    tt = np.arange(n) / SR
    return lowpass(out, 3500) * np.minimum(1, (dur - tt) / 0.3) * vel * 0.7
def clarinet(f, dur, vel=1.0):  # odd-harmonic woody tone, soft attack, gentle vibrato
    n = int(dur * SR); tt = np.arange(n) / SR
    v = 1 + 0.005 * np.sin(2 * np.pi * 4.8 * tt) * np.minimum(1, tt / 0.5)
    ph = 2 * np.pi * np.cumsum(f * v) / SR
    x = np.sin(ph) + 0.33 * np.sin(3 * ph) + 0.12 * np.sin(5 * ph) + bandpass(rng.standard_normal(n), f, f * 4) * 0.05
    x = lowpass(x, 2600)
    env = np.minimum(1, tt / 0.15) * np.minimum(1, np.maximum(0, (dur - tt) / 0.4))
    return x * env * vel * 0.35
def glasspad(freqs, dur, att=1.0, rel=1.4):  # bowed-glass / glass-harmonica pad: pure sines, slow beating shimmer
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for d, a in ((0, 1), (0.7, .6), (-0.6, .6)):
            x += a * np.sin(2 * np.pi * (f + d) * tt + rng.uniform(0, 6))
        x += 0.15 * np.sin(2 * np.pi * f * 2 * tt)
    env = np.minimum(1, (tt / att) ** 1.5) * np.minimum(1, np.maximum(0, (dur - tt) / rel))
    return x * env / len(freqs) * 0.5
def mp(sig, t, g=1.0, pan=0.0): place(sig, max(0, t), g, pan, "music")
# F major: F – Dm7 – Bbmaj7 – C – Am7 – Bb – Gm7 – Csus – F … following desktop → tablet → phone → features → trio
CH = [(0.0, 2.75, [41, 57, 60, 65, 69]), (2.75, 5.45, [38, 57, 60, 62, 65]), (5.45, 8.3, [46, 57, 62, 65, 69]), (8.3, 11.0, [48, 55, 60, 64, 67]),
      (11.0, 12.8, [45, 55, 60, 64, 67]), (12.8, 14.9, [46, 58, 62, 65, 70]), (14.9, 16.05, [43, 58, 62, 65, 70]), (16.05, 17.6, [48, 55, 60, 65, 67]),
      (17.6, 19.6, [41, 57, 60, 65, 72]), (19.6, 21.45, [46, 57, 62, 65, 69]), (21.45, 23.2, [48, 55, 60, 64, 67]), (23.2, 25.5, [41, 57, 60, 65, 69])]
for i, (a, b, ns) in enumerate(CH):
    st = a - (0 if a == 0 else 0.3)
    mp(glasspad([note(m) for m in ns[1:]], b - a + 1.6, att=0.05 if a == 0 else 0.9, rel=1.3), st, 0.55)
    mp(glasspad([note(ns[0])], b - a + 1.3, att=0.05 if a == 0 else 0.6, rel=1.0), st, 0.45)
    # rolled (strummed-by-hand) guitar chord, free spread
    for k, m in enumerate([ns[0]] + ns[1:5]):
        mp(guitar(note(m), 0.6, 2.6), a + 0.03 + k * rng.uniform(0.035, 0.08), 0.42, -0.35 + 0.17 * k)
# free guitar melody (rubato, no grid)
GM = [(0.4, 72, .6), (0.95, 74, .5), (1.6, 77, .6), (2.3, 76, .45), (3.3, 74, .5), (4.2, 72, .45), (6.0, 77, .55), (6.7, 81, .55), (7.5, 79, .45),
      (9.0, 79, .5), (9.6, 84, .55), (10.3, 83, .45), (11.4, 79, .5), (12.1, 76, .45), (13.4, 77, .5), (13.95, 81, .5), (14.4, 86, .6), (15.3, 84, .45),
      (16.2, 79, .5), (16.9, 83, .5), (17.65, 84, .6), (18.3, 88, .55), (19.0, 89, .5), (20.1, 84, .5), (21.0, 81, .45), (22.2, 77, .5), (23.3, 84, .55), (24.0, 81, .4)]
for t0, m, v in GM: mp(guitar(note(m), v, 2.2), t0, 0.7, 0.2 * np.sin(t0))
# soft clarinet phrases (long, singing)
for t0, m, d in ((2.8, 81, 1.4), (4.2, 79, 1.1), (5.6, 77, 1.0), (6.7, 81, 1.4), (8.4, 79, 1.0), (9.5, 84, 1.5), (12.9, 82, 1.2), (14.5, 81, 1.0),
                 (17.7, 84, 1.0), (18.7, 86, 1.0), (19.7, 89, 1.6), (21.5, 84, 1.3)):
    mp(clarinet(note(m), d, 0.8), t0, 0.33, -0.25)
# cinematic glass swell into the trio / tagline
mp(glasspad([note(m) for m in [53, 60, 65, 69, 72, 77]], 2.4, 2.0, 0.3), 17.4, 0.55)

# =================== ekran-ekran SFX: elastic window stretch, reflow "settle" whoosh, trackpad clicks, marble chips, key jingle, glass two-tone ===================
def stretch(dur):  # elastic rubber stretch / creak while the window is dragged
    n = int(dur * SR); tt = np.arange(n) / SR
    f = np.geomspace(140, 420, n) * (1 + 0.04 * np.sin(2 * np.pi * 7 * tt))
    s = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * 0.3
    s = svf_band(s + rng.standard_normal(n) * 0.2, np.geomspace(500, 1600, n), 2.0)
    s /= np.max(np.abs(s)) + 1e-9
    return s * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.8 * 0.5
def settle():  # blocks sliding into place: soft cardboard slides + a low wooden knock
    out = np.zeros(int(0.7 * SR))
    for k in range(3):
        s = swipe(0.12, 900, 3500, 0.5); j = int((0.04 + 0.07 * k + rng.uniform(0, .02)) * SR); out[j:j + len(s)] += s
    n = int(0.3 * SR); tt = np.arange(n) / SR; kn = np.sin(2 * np.pi * 190 * tt) * np.exp(-tt / 0.04) * 0.7
    j = int(0.26 * SR); out[j:j + n] += kn
    return out
def tpclick():  # trackpad click: tiny bright double tick
    a = tick(3800, 0.02, 0.8); b = tick(2400, 0.025, 0.6); out = np.zeros(int(0.06 * SR)); out[:len(a)] += a; j = int(0.018 * SR); out[j:j + len(b)] += b
    return out
def marble(f=1900):  # glass marble tick for date chips
    n = int(0.3 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.05) + 0.5 * np.sin(2 * np.pi * f * 2.4 * tt) * np.exp(-tt / 0.025)) * np.minimum(1, tt / 0.0008) * 0.5
def keys():  # small key-ring jingle (booking confirmed)
    n = int(0.7 * SR); out = np.zeros(n)
    for k in range(9):
        f = rng.uniform(3500, 7500); d = int(0.25 * SR); tt = np.arange(d) / SR
        b = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.03) + highpass(rng.standard_normal(d), 4000) * np.exp(-tt / 0.006) * 0.4
        j = int((rng.random() ** 1.5) * 0.35 * SR); out[j:j + d] += b[:n - j] * rng.uniform(.3, 1)
    return out * 0.4
def pebble():  # pin landing: small pebble on wood
    n = int(0.25 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * 520 * tt) * np.exp(-tt / 0.02) * 0.6 + bandpass(rng.standard_normal(n), 1200, 5000) * np.exp(-tt / 0.008) * 0.5
def windchime(notes, span=0.9):
    out = np.zeros(int((span + 1.6) * SR))
    for k, m in enumerate(notes):
        c = chime(note(m), 1.4, rng.uniform(.5, .9)); j = int((k * span / len(notes) + rng.uniform(0, .05)) * SR); out[j:j + len(c)] += c[:len(out) - j]
    return out * 0.5
def paper(dur=0.25):
    n = int(dur * SR); tt = np.arange(n) / SR
    return bandpass(rng.standard_normal(n), 2000, 8000) * (0.5 + 0.5 * (rng.random(n) < 0.3)) * np.sin(np.pi * tt / dur) * 0.4
sp(guitar(note(77), 0.6, 1.5), 0.0, 0.0)
sp(tpclick(), 0.02, 0.3); sp(hop(0.3), T["curIn"], 0.15, 0.4)
sp(tpclick(), T["dcard"], 0.45, 0.0); sp(paper(), T["dcard"] + 0.03, 0.35)
sp(hop(0.25), 4.65, 0.12, 0.5); sp(tpclick(), T["grab"], 0.5, 0.6)
for a, b in (T["m1"], T["m2"]):
    sp(stretch(b - a + 0.1), a, 0.5, 0.5); sp(settle(), b - 0.05, 0.5); sp(sparkle(6, 0.25, 0.5), b + 0.1, 0.2)
sp(tpclick(), T["release"], 0.35, 0.3); sp(hop(0.25), 9.6, 0.12, 0.5)
for a, b, f, g in T["sc"]: sp(soft_whoosh(b - a + 0.15, 300 if g > f else 2500, 2500 if g > f else 300), a, 0.25, 0.0)
sp(tpclick(), T["card"], 0.45); sp(paper(), T["card"] + 0.03, 0.3)
sp(swipe(0.14, 2500, 7000, 0.6), 12.05, 0.12, -0.6)
sp(marble(1900), T["day0"], 0.45, -0.2); sp(marble(2400), T["day2"], 0.45, 0.2); sp(glide(1200, 2600, 0.25, 0.5), T["day2"] + 0.05, 0.12)
sp(tpclick(), T["btn"], 0.45); sp(keys(), T["btn"] + 0.05, 0.45); sp(chime(note(89), 1.4), T["toast"], 0.3)
sp(tpclick(), T["wa"], 0.4, -0.2); sp(glass(2093, 0.4), T["msg1"], 0.4, 0.5); sp(glass(2637, 0.4), T["msg1"] + 0.12, 0.4, 0.5)
sp(soft_whoosh(0.45, 3000, 500), T["pin"], 0.22); sp(pebble(), T["pin"] + 0.3, 0.6)
sp(tpclick(), T["pintap"], 0.4); sp(chime(note(84), 1.0), T["pintap"] + 0.08, 0.2)
sp(hop(0.3), 17.1, 0.15, 0.6)
sp(soft_whoosh(0.6, 400, 3000), T["trio"], 0.25); sp(windchime([77, 81, 84, 88, 89, 93], 0.9), T["minA"], 0.45)
sp(shimmer_up(0.8), T["twave"], 0.25); sp(sparkle(12, 0.6, 0.7), T["glint"], 0.3)
sp(riser(0.6, 5000), T["drop"] - 0.6, 0.18)
sp(boom(1.4), T["drop"], 0.4); sp(shimmer_up(0.8), T["drop"] + 0.02, 0.25)
sp(soft_whoosh(0.6, 2500, 7000), T["sweep"], 0.18, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.2)
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.2); sp(boom(1.0), T["tile"], 0.3)
sp(hop(0.3), T["cur0"], 0.25, 0.2); sp(shimmer_up(0.5), T["wave2_0"], 0.25, -0.2)
sp(tpclick(), T["click2"], 0.45); sp(sparkle(10, 0.4, 0.7), T["click2"] + 0.02, 0.3)
sp(soft_whoosh(0.5, 800, 5000), T["wm"], 0.2); sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.14); sp(chime(note(96), 1.2), T["pill"], 0.2)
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
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/53975542-c62b-55ff-9f78-66b45962650c/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest)
