import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 2.0
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(57)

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


# =============================== day SFX: site tetris (dental clinic) ===============================
def busy_tone(dur=0.32):  # landline busy beep (480+620 Hz), slightly filtered like a phone line
    n = int(dur * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 480 * t) + np.sin(2 * np.pi * 620 * t)) * np.minimum(1, t / 0.01) * np.minimum(1, (dur - t) / 0.02)
    return bandpass(x, 300, 3400) * 0.45
def ring_rattle(dur=2.2):  # old phone bell rattle
    n = int(dur * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 1700 * t) + 0.6 * np.sin(2 * np.pi * 2300 * t)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 19 * t)))
    return x * np.minimum(1, t / 0.05) * np.exp(-t / 1.4) * 0.12
def chip8(f0, f1, dur=0.12, amp=1.0):  # square-wave blip sweep (tetris console)
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.geomspace(f0, f1, n); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sign(np.sin(ph)) * np.exp(-t / (dur * 0.6)) * 0.18 * amp
def block_land(seed):  # chunky block lands: low thock + plastic click
    r = np.random.default_rng(seed); n = int(0.25 * SR); t = np.arange(n) / SR
    th = np.sin(2 * np.pi * (90 + 60 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.06)
    ck = bandpass(r.standard_normal(n), 1800, 6000) * np.exp(-t / 0.008) * 0.6
    return th * 0.9 + ck
def fall_whistle(dur=0.38):  # short falling sweep
    n = int(dur * SR); t = np.arange(n) / SR
    x = svf_band(rng.standard_normal(n), np.geomspace(4000, 900, n), 2.5); x /= np.max(np.abs(x)) + 1e-9
    return x * (t / dur) * 0.35
def ratchet(n_clicks=4, span=0.28):
    out = np.zeros(int((span + 0.05) * SR))
    for k in range(n_clicks):
        c = tick(3000 - k * 200, 0.02, 1.0); i = int(k * span / n_clicks * SR); out[i:i + len(c)] += c
    return out
def buzz_wrong(dur=0.35):  # stuck piece error buzz
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sign(np.sin(2 * np.pi * 110 * t)) * lowpass(np.ones(n), 50) * np.exp(-t / 0.2) * 0.12
def line_clear():  # 8-bit arpeggio up
    out = np.zeros(int(0.6 * SR))
    for k, m in enumerate([72, 76, 79, 84, 88]):
        c = chip8(note(m), note(m), 0.1, 1.0); i = int(k * 0.07 * SR); out[i:i + len(c)] += c
    return out
def booking_ding():
    a = fm_bell(1760, 0.6, 1.0, 2.0); b = fm_bell(2637, 0.7, 1.0, 2.0)
    out = np.zeros(len(b) + int(0.08 * SR)); out[:len(a)] += a; out[int(0.08 * SR):int(0.08 * SR) + len(b)] += b
    return out

# ---- claw-machine SFX ----
def claw_whir(dur):  # small gear motor of the claw carriage
    n = int(dur * SR); t = np.arange(n) / SR
    f = 160 + 25 * np.sin(2 * np.pi * 3 * t)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + bandpass(rng.standard_normal(n), 1500, 4000) * 0.4
    return lowpass(x, 2500) * np.minimum(1, t / 0.03) * np.minimum(1, (dur - t) / 0.05) * 0.18
def clamp_clack():  # metal prongs close
    r = np.random.default_rng(7); n = int(0.18 * SR); t = np.arange(n) / SR
    m = (np.sin(2 * np.pi * 1850 * t) + 0.7 * np.sin(2 * np.pi * 2730 * t)) * np.exp(-t / 0.03)
    return m * 0.35 + bandpass(r.standard_normal(n), 2000, 7000) * np.exp(-t / 0.006) * 0.8
def cable_zip(dur, up=True):  # cable reel
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.geomspace(900, 1800, n) if up else np.geomspace(1800, 900, n)
    x = svf_band(rng.standard_normal(n), f, 6.0); x /= np.max(np.abs(x)) + 1e-9
    return x * np.minimum(1, t / 0.02) * np.minimum(1, (dur - t) / 0.03) * 0.22
def arcade_btn():  # chunky arcade button
    n = int(0.14 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (140 + 80 * np.exp(-t / 0.01)) * t) * np.exp(-t / 0.04) * 0.9 + tick(4200, 0.02, 0.6)[:n].sum() * 0
def chute_rattle():  # plastic piece rattles down the chute
    out = np.zeros(int(0.45 * SR))
    for k, d in enumerate([0, 0.06, 0.13, 0.19, 0.27]):
        c = block_land(100 + k) * (0.9 - k * 0.15); i = int(d * SR); out[i:i + len(c)] += c[:len(out) - i]
    return out
def arcade_coin():
    a = chip8(note(83), note(83), 0.07); b = chip8(note(88), note(88), 0.25)
    out = np.zeros(len(b) + int(0.07 * SR)); out[:len(a)] += a; out[int(0.07 * SR):] += b
    return out
def scamper(dur=0.7):  # little feet running off
    out = np.zeros(int((dur + 0.05) * SR))
    for k in range(int(dur / 0.07)):
        c = tap(260 + (k % 2) * 60, 0.06); i = int(k * 0.07 * SR); out[i:i + len(c)] += c[:len(out) - i] * 0.6
    return out

# ---- slot machine SFX (new) ----
def reel_spin(dur, r0=28, r1=5, f=2100):  # decelerating click rattle of a spinning reel
    out = np.zeros(int((dur + 0.1) * SR)); tt = 0.0
    while tt < dur:
        q = tt / dur; rate = r0 + (r1 - r0) * q
        c = tick(f * (0.9 + 0.2 * rng.random()), 0.02, 0.8); i = int(tt * SR); out[i:i + len(c)] += c[:len(out) - i]
        tt += 1.0 / rate
    return lowpass(out, 6000) * 0.8
def reel_stop():  # heavy mechanical clunk
    n = int(0.25 * SR); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (180 - 300 * t) * t) * np.exp(-t / 0.05)
    clk = bandpass(rng.standard_normal(n), 1500, 4500) * np.exp(-t / 0.012)
    return body * 0.8 + clk * 0.6
def lever_pull(dur=0.35):  # spring stretch creak + ratchet
    n = int(dur * SR); t = np.arange(n) / SR
    cr = bandpass(rng.standard_normal(n), 700, 1300) * np.exp(-((t - dur / 2) / (dur / 2)) ** 2) * 0.5
    sp_ = np.sin(2 * np.pi * (300 + 700 * t / dur) * t) * 0.15 * np.exp(-t / 0.3)
    out = cr + sp_; r = ratchet(5, dur * 0.8); out[:len(r)] += r[:n] * 0.6
    return out
def spring_back():
    n = int(0.5 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 220 * t * (1 + 0.3 * np.sin(2 * np.pi * 14 * t))) * np.exp(-t / 0.12) * 0.5
def coin_ting(f):
    return fm_bell(f, 0.35, 1.8, 3.1, 0.6)
def jackpot_bells(dur=1.2):
    out = np.zeros(int((dur + 0.6) * SR))
    for k in range(int(dur / 0.06)):
        f = [2093, 2637, 3136, 2637][k % 4] * (1 + 0.004 * rng.standard_normal())
        c = fm_bell(f, 0.3, 1.2, 2.0, 0.5); i = int(k * 0.06 * SR); out[i:i + len(c)] += c[:len(out) - i]
    return out
def lose_jingle():  # 3 descending 8-bit blips
    out = np.zeros(int(0.6 * SR))
    for k, (a, b) in enumerate([(660, 600), (520, 470), (330, 220)]):
        c = chip8(a, b, 0.14 if k < 2 else 0.22); i = int(k * 0.15 * SR); out[i:i + len(c)] += c[:len(out) - i]
    return out

# ---- code-rain SFX
def digi_tick(f, dur=0.03):  # tiny digital glyph tick (sine blip, fast decay)
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t / 0.008) * 0.8
def rain_bed(dur, rate, seed, f0=2200, f1=5200):  # stream of glyph ticks
    r = np.random.default_rng(seed); out = np.zeros(int(dur * SR) + SR // 10); tt = 0.0
    while tt < dur:
        s = digi_tick(r.uniform(f0, f1)) * r.uniform(0.3, 1.0); i = int(tt * SR); out[i:i + len(s)] += s[:len(out) - i]
        tt += r.exponential(1.0 / rate)
    return out
def data_fill(dur=0.35, f0=500, f1=1600):  # block fills: rising stepped square chirp + clicks
    n = int(dur * SR); t = np.arange(n) / SR; steps = np.floor(t / dur * 8) / 8
    f = f0 + (f1 - f0) * steps; ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sign(np.sin(ph)) * 0.25 * np.exp(-t / (dur * 0.9)) * np.clip(t / 0.01, 0, 1)
def skitter(dur=0.45, seed=3):  # bug legs scuttling
    r = np.random.default_rng(seed); out = np.zeros(int(dur * SR) + 400)
    for k in range(int(dur * 38)):
        n = 250; s = bandpass(r.standard_normal(n), 2500, 7000) * np.exp(-np.arange(n) / 60) * r.uniform(.4, 1)
        i = int(k / 38 * SR); out[i:i + n] += s
    return out
def squish(dur=0.3):  # wet squash: lowpassed noise burst + downward thump
    n = int(dur * SR); t = np.arange(n) / SR
    nz = lowpass(np.random.default_rng(9).standard_normal(n), 900) * np.exp(-t / 0.06)
    return nz * 0.9 + thud(160, 60, dur)[:n] * 0.6
def bonk():  # hollow wooden bonk on the head
    n = int(0.3 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 620 * t) * 0.7 + np.sin(2 * np.pi * 1290 * t) * 0.3) * np.exp(-t / 0.05)

# ---- zoom / paper SFX
def paper_flutter(dur, seed, rate=14):  # paper notes fluttering on the board
    r = np.random.default_rng(seed); out = np.zeros(int(dur * SR) + SR // 5); tt = 0.0
    while tt < dur:
        n = int(r.uniform(0.03, 0.07) * SR); s = bandpass(r.standard_normal(n), 900, 5000) * np.hanning(n) * r.uniform(.3, 1)
        i = int(tt * SR); out[i:i + n] += s[:len(out) - i]; tt += r.exponential(1.0 / rate)
    return out
def tear(dur=0.28):  # tear-off tab rips
    r = np.random.default_rng(5); n = int(dur * SR); t = np.arange(n) / SR
    nz = bandpass(r.standard_normal(n), 1500, 7000) * (0.5 + 0.5 * (r.random(n) > 0.6)) * np.exp(-t / 0.12)
    return nz * np.clip(t / 0.01, 0, 1)
def zoom_rush(dur):  # rising rush with pitch sweep: the camera dives into the tab
    n = int(dur * SR); t = np.arange(n) / SR; p = t / dur
    nz = np.random.default_rng(8).standard_normal(n)
    out = np.zeros(n); seg = 2048
    for i in range(0, n, seg):
        fc = 300 * (25 ** (p[i]**1.6)); out[i:i + seg] = bandpass(nz[i:i + seg + 0], max(80, fc * .6), min(16000, fc * 1.6 + 200))[:len(out[i:i+seg])]
    f = 120 * (12 ** (p ** 2)); tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.35
    return (out * 0.7 + tone) * (p ** 1.3) * np.clip((dur - t) / 0.03, 0, 1)
def zslam(k):  # block zooms in and slams: short down-swish + thock + pitched glass
    w = whoosh(0.22, 4000, 600, 0.9, 0.3) * 0.5; th = thock()
    out = np.zeros(int(0.5 * SR)); out[:len(w)] += w; i = int(0.2 * SR); out[i:i + len(th)] += th[:len(out) - i]
    return out
def inflate(f0, f1, dur=0.3):  # hero photo pumps up: rising rubbery tone
    n = int(dur * SR); t = np.arange(n) / SR; f = f0 + (f1 - f0) * (t / dur) ** 0.7
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.exp(-t / (dur * .6)) * np.clip(t / 0.01, 0, 1) * 0.6
def key_jingle():  # bunch of keys
    r = np.random.default_rng(11); out = np.zeros(int(0.5 * SR))
    for k in range(6):
        s = glass(r.uniform(3000, 5200), 0.25) * r.uniform(.4, 1); i = int(r.uniform(0, 0.12) * SR); out[i:i + len(s)] += s[:len(out) - i]
    return out

def wood_clack(seed, f=1800):  # hard wooden book edge hits the next one
    r = np.random.default_rng(seed); n = int(0.09 * SR); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.012) + 0.6 * np.sin(2 * np.pi * f * 1.52 * t) * np.exp(-t / 0.008)
    noise = bandpass(r.standard_normal(n), 1500, 6000) * np.exp(-t / 0.006) * 0.5
    return (body + noise) * 0.8
def book_thud(seed):  # book slaps flat on the shelf
    r = np.random.default_rng(seed); n = int(0.25 * SR); t = np.arange(n) / SR
    return thud(160, 60, 0.25)[:n] * 0.8 + lowpass(r.standard_normal(n), 1200) * np.exp(-t / 0.025) * 0.6
def rewind(dur=0.45):  # tape-rewind chirp: fast rising warble + noise
    n = int(dur * SR); t = np.arange(n) / SR; f = 300 + 2600 * (t / dur) ** 1.5 + 120 * np.sin(2 * np.pi * 22 * t)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 + highpass(rng.standard_normal(n), 2500) * 0.25
    return lowpass(s, 5000) * np.clip(t / 0.03, 0, 1) * np.clip((dur - t) / 0.05, 0, 1)
def desk_bell():  # reception desk bell: bright inharmonic ring
    out = fm_bell(2637, 1.6, 1.1, 2.76, 1.0); b = fm_bell(3951, 1.2, 0.8, 1.41, 1.0); out[:len(b)] += 0.5 * b
    return out
def page_flip(seed):  # quick paper riffle as a book flies
    r = np.random.default_rng(seed); n = int(0.22 * SR); t = np.arange(n) / SR
    env = np.abs(np.sin(2 * np.pi * 28 * t)) * np.exp(-t / 0.09)
    return bandpass(r.standard_normal(n), 2000, 8000) * env * 0.7

# ---- pinball SFX (new) ----
def bumper_hit(f, seed):  # pop bumper: hard plastic thwack + bright metallic ring rising slightly
    r = np.random.default_rng(seed); n = int(0.4 * SR); t = np.arange(n) / SR
    knock = bandpass(r.standard_normal(n), 800, 5000) * np.exp(-t / 0.008) * 0.8
    fr = f * (1 + 0.04 * np.minimum(1, t / 0.05))
    ring = (np.sin(2 * np.pi * np.cumsum(fr) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(fr * 2.01) / SR)) * np.exp(-t / 0.12) * 0.5
    return knock + ring
def flipper_clack(seed):  # solenoid flipper: low thump + click
    r = np.random.default_rng(seed); n = int(0.18 * SR); t = np.arange(n) / SR
    return thud(110, 55, 0.18)[:n] * 0.9 + highpass(r.standard_normal(n), 3000) * np.exp(-t / 0.004) * 0.5
def ball_roll(dur, seed):  # steel ball rolling on wood: filtered rumble with flutter
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    x = bandpass(r.standard_normal(n), 150, 900) * (0.7 + 0.3 * np.sin(2 * np.pi * 17 * t))
    return x * np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.08, 0, 1) * 0.5
def drain_buzz(dur=0.5):  # ball lost: two low square buzzes
    out = np.zeros(int(dur * SR))
    for k, f in enumerate([196, 147]):
        n = int(0.18 * SR); t = np.arange(n) / SR
        s = np.sign(np.sin(2 * np.pi * f * t)) * 0.35 * np.exp(-t / 0.15); i0 = int(k * 0.2 * SR); out[i0:i0 + n] += lowpass(s, 2500)
    return out
def plunger_pull(dur=0.45):  # spring stretching: rising metallic creak
    n = int(dur * SR); t = np.arange(n) / SR; f = 600 + 900 * t / dur
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 40 * t)) * 0.25
    return s * np.clip(t / 0.05, 0, 1)
def plunger_fire():  # spring release: twang + launch swish
    n = int(0.5 * SR); t = np.arange(n) / SR
    tw = np.sin(2 * np.pi * 220 * t + 3 * np.sin(2 * np.pi * 9 * t)) * np.exp(-t / 0.12) * 0.5
    out = tw + thock()[:n] * 0.6 if len(thock()) >= n else tw
    return out
def score_count(n_steps=6, f0=1568):  # LED score ticking up
    out = np.zeros(int(0.5 * SR))
    for k in range(n_steps):
        s = chip8(f0 * 2 ** (k / 12), f0 * 2 ** (k / 12), 0.05, 0.5); i0 = int(k * 0.045 * SR); out[i0:i0 + len(s)] += s[:len(out) - i0]
    return out

def kick():
    n = int(0.42 * SR); t = np.arange(n) / SR
    f = 48 + 130 * np.exp(-t / 0.03)
    s = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.17))
    c = lowpass(rng.standard_normal(n), 4000) * np.exp(-t / 0.003) * 0.4
    return s + c

def clap(vel=1.0):
    n = int(0.25 * SR); t = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 1000, 5000)
    env = np.exp(-t / 0.09)
    for off in (0.0, 0.012, 0.025):
        j = int(off * SR); env[j:j + int(0.006 * SR)] += 1.3
    return x * env * 0.6 * vel

def hat(open_=False, vel=1.0):
    d = 0.18 if open_ else 0.045; n = int(d * SR); t = np.arange(n) / SR
    return highpass(rng.standard_normal(n), 7500, 2) * np.exp(-t / (0.07 if open_ else 0.013)) * vel

def shaker(vel=1.0):
    n = int(0.08 * SR); t = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 5000, 12000)
    return x * np.sin(np.pi * t / t[-1]) ** 2 * vel * 0.5

# =============== MUSIC: 100 BPM dembow groove in D minor (marimba + EP stabs + 808) ===============
from timeline import GRID0
BEAT = 0.6; S16 = 0.15; BARD = 2.4
DROP = T["drop"]; END = 22.8; CUT0, CUT1 = 4.32, 5.45; GAP = (17.4, 18.0)
def in_rng(t, r): return r[0] <= t < r[1]
def silent(t): return in_rng(t, (CUT0, CUT1)) or t >= END
kick_times = []

def kick808():
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 46 + 150 * np.exp(-t / 0.025)
    s = np.tanh(2.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2))
    c = bandpass(rng.standard_normal(n), 1500, 6000) * np.exp(-t / 0.002) * 0.5
    return s + c
def snare_rg(vel=1.0):  # tight reggaeton snare
    n = int(0.2 * SR); t = np.arange(n) / SR
    nz = bandpass(rng.standard_normal(n), 1800, 9000) * np.exp(-t / 0.055)
    tone = np.sin(2 * np.pi * (240 - 40 * t / 0.2) * t) * np.exp(-t / 0.04) * 0.6
    return (nz + tone) * vel * 0.8
def rim(vel=1.0):
    n = int(0.06 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1650 * t) * 0.6 + bandpass(rng.standard_normal(n), 2000, 7000)) * np.exp(-t / 0.01) * vel
def timbale(f, vel=1.0):
    n = int(0.3 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.09) + 0.4 * np.sin(2 * np.pi * f * 2.3 * t) * np.exp(-t / 0.05)
    return (s + bandpass(rng.standard_normal(n), 1500, 6000) * np.exp(-t / 0.006) * 0.6) * vel * 0.6
def bass808(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    ff = f * (1 + 0.5 * np.exp(-t / 0.02))
    s = np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(ff) / SR))
    env = np.minimum(1, t / 0.004) * np.minimum(1, (dur - t) / 0.03) * (0.75 + 0.25 * np.exp(-t / 0.15))
    return lowpass(s, 700) * env * 0.85
def ep(freqs, dur=0.32, vel=1.0):  # electric-piano stab (tine + bark)
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs:
        mod = np.sin(2 * np.pi * f * 14 * t) * 0.9 * np.exp(-t / 0.012)
        s += np.sin(2 * np.pi * f * t + mod) * np.exp(-t / 0.28) + 0.25 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.12)
    s *= (1 + 0.15 * np.sin(2 * np.pi * 5.5 * t)) * np.minimum(1, t / 0.003) * np.minimum(1, (dur - t) / 0.03)
    return s * vel / len(freqs) * 0.9
def marimba(f, dur=0.6, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.3) + 0.45 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t / 0.05) \
        + 0.15 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / 0.015)
    s += bandpass(rng.standard_normal(n), 2000, 7000) * np.exp(-t / 0.003) * 0.25
    return s * np.minimum(1, t / 0.0015) * vel * 0.7
def pad2(freqs, dur, vel=1.0, cutoff=1500):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.12):
            ph = rng.uniform(0, 6); s += np.sin(2 * np.pi * f * 2 ** (det / 12) * t + ph) + 0.3 * np.sin(4 * np.pi * f * 2 ** (det / 12) * t + ph)
    s = lowpass(s, cutoff)
    return s * np.minimum(1, t / 0.15) * np.minimum(1, (dur - t) / 0.3) * vel / (len(freqs) * 2)
def brass(freqs, dur=0.4):  # synth brass stab for the drop
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs:
        for det in (-0.1, 0.0, 0.1):
            ff = f * 2 ** (det / 12); s += signal.sawtooth(2 * np.pi * ff * t + rng.uniform(0, 6))
    cut = 600 + 4000 * np.exp(-t / 0.08)
    out = np.zeros(n); seg = 512
    for i in range(0, n, seg):
        out[i:i + seg] = lowpass(s[max(0, i - 2048):i + seg], cut[i])[-len(s[i:i + seg]):]
    return out * np.minimum(1, t / 0.005) * np.exp(-t / 0.25) / (len(freqs) * 3)

CH = {"Dm": [62, 65, 69], "Bb": [62, 65, 70], "F": [60, 65, 69], "C": [60, 64, 67], "Gm": [62, 67, 70], "A": [61, 64, 69], "Am": [60, 64, 69]}
RT = {"Dm": 38, "Bb": 34, "F": 41, "C": 36, "Gm": 43, "A": 45, "Am": 45}
PROG = [["Dm"], ["Bb"], ["Gm"], ["A"], ["Dm"], ["Bb"], ["Gm", "A"], ["Dm"], ["Bb"]]
def chord_at(t):
    b = int((t - GRID0) // BARD); b = max(0, min(b, len(PROG) - 1)); pr = PROG[b]
    half = ((t - GRID0) % BARD) >= BARD / 2
    return pr[1] if (len(pr) > 1 and half) else pr[0]

# drums + bass + EP on a 16th grid
for i in range(int((END - GRID0) / S16) + 1):
    tt = round(GRID0 + i * S16, 4)
    if tt >= END or silent(tt): continue
    pos = i % 8  # position in a 2-beat dembow cell
    gap = in_rng(tt, GAP)
    ch = chord_at(tt); r = note(RT[ch])
    if pos in (0, 4) and not gap:
        place(kick808(), tt, 0.9, 0.0, "drum"); kick_times.append(tt)
    if pos in (3, 6) and not gap:
        place(snare_rg(1.0), tt, 0.5, 0.05, "drum")
        if tt >= DROP: place(clap(0.8), tt, 0.3, 0.0, "drum")
    if not gap:
        place(shaker(1.0 if i % 2 else 0.55), tt, 0.16, -0.35, "drum")
        if tt >= 8.4 and pos in (2, 6): place(hat(True, 0.7), tt, 0.14, 0.35, "drum")
        if pos in (1, 5) and tt >= 3.0: place(rim(0.6), tt, 0.12, 0.4, "drum")
    # bass
    if not gap:
        for p_, ln, mul in ((0, 3, 1), (3, 1, 1), (4, 2, 1), (6, 2, 1.5)):
            if pos == p_: place(bass808(r * mul, ln * S16 * 0.95), tt, 0.6, 0.0, "music")
    # EP skank on the snare positions, from the second fader
    if tt >= 3.6 and pos in (3, 6) and not gap:
        place(ep([note(m) for m in CH[ch]], 0.3, 1.0), tt, 0.42 if tt < DROP else 0.48, 0.15, "music")
# timbale fills at bar ends
for tb in (8.4 - 0.6, 15.6 - 0.6):
    for k, f in enumerate([520, 520, 390, 390]):
        place(timbale(f, 0.6 + 0.1 * k), tb + k * S16, 0.32, (-0.3, 0.3)[k % 2], "drum")
# snare roll into the drop
for k in range(16):
    place(snare_rg(0.3 + 0.05 * k), GAP[0] + k * 0.0375, 0.35, 0.0, "drum")
# marimba hook from bar 2 (6.0 s)
A_ = [(0, 81, 2), (2, 77, 1), (3, 74, 1), (4, 77, 2), (6, 82, 2), (8, 81, 2), (10, 79, 1), (11, 77, 1), (12, 76, 2), (14, 74, 2)]
B_ = [(0, 82, 2), (3, 81, 2), (6, 79, 2), (8, 77, 2), (10, 79, 1), (11, 81, 1), (12, 79, 2), (14, 74, 2)]
C_ = [(0, 77, 2), (3, 81, 2), (6, 84, 2), (8, 84, 2), (10, 79, 2), (12, 76, 2), (14, 79, 2)]
D_ = [(0, 81, 2), (3, 76, 2), (6, 72, 2), (8, 76, 2), (10, 81, 2), (12, 84, 2), (14, 88, 2)]
E_ = [(0, 76, 2), (2, 72, 1), (3, 76, 1), (4, 81, 2), (6, 79, 2), (8, 76, 2), (10, 74, 1), (11, 72, 1), (12, 69, 2), (14, 72, 2)]
F_ = [(0, 76, 2), (2, 73, 1), (3, 76, 1), (4, 81, 2), (6, 79, 2), (8, 76, 2), (10, 73, 1), (11, 76, 1), (12, 81, 2), (14, 85, 2)]
G_ = [(0, 82, 2), (3, 79, 2), (6, 74, 2), (8, 76, 2), (10, 73, 1), (11, 76, 1), (12, 81, 2), (14, 79, 2)]
RHY = [[(0, 2), (2, 1), (3, 1), (4, 2), (6, 2), (8, 2), (10, 1), (11, 1), (12, 2), (14, 2)],
       [(0, 2), (3, 2), (6, 2), (8, 2), (10, 1), (11, 1), (12, 2), (14, 2)],
       [(0, 1), (1, 1), (2, 2), (4, 2), (7, 1), (8, 2), (10, 2), (12, 1), (13, 1), (14, 2)]]
CONT = {2: [2, 3, 5, 4, 3, 2, 4, 5, 3, 4], 3: [4, 5, 3, 2, 3, 4, 2, 1], 4: [1, 2, 4, 3, 5, 4, 2, 3, 4, 2], 5: [4, 3, 5, 4, 2, 3, 4, 5, 3, 1],
        6: [2, 3, 4, 5, 4, 3, 4, 5], 7: [1, 3, 4, 5, 4, 5, 3, 4, 5, 4], 8: [4, 5, 3, 4, 2, 3, 1, 2]}
RSEL = {2: 0, 3: 1, 4: 2, 5: 0, 6: 1, 7: 2, 8: 1}
for b in range(2, 9):
    rh = RHY[RSEL[b]]; ct = CONT[b]
    for j, (p_, ln) in enumerate(rh):
        tt = GRID0 + b * BARD + p_ * S16
        if silent(tt) or in_rng(tt, (GAP[0] - 0.3, GAP[1])): continue
        tones = sorted({m + 12 * o for m in CH[chord_at(tt)] for o in (1, 2)})
        m = tones[min(len(tones) - 1, ct[j % len(ct)] + 1)]
        g = 0.34 if b < 7 else 0.38
        place(marimba(note(m), 0.7), tt, g, -0.2, "music")
        place(marimba(note(m) * 1.004, 0.7), tt + 0.01, g * 0.4, 0.3, "music")
        if b >= 7: place(marimba(note(m + 12), 0.5), tt, g * 0.4, 0.1, "music")
# soft pad bed from 6.0, fuller after the drop
for b in range(2, 9):
    t0 = GRID0 + b * BARD
    for k, ch in enumerate(PROG[b]):
        ts = t0 + k * BARD / len(PROG[b]); ln = BARD / len(PROG[b])
        if in_rng(ts, GAP): continue
        place(pad2([note(m - 12) for m in CH[ch]] + [note(CH[ch][0])], ln + 0.2, 1.0, 1300 if b < 7 else 2000), ts, 0.5 if b < 7 else 0.7, 0.0, "music")
# drop brass stabs
for ts in (DROP, DROP + 0.45, 20.4, 20.85):
    place(brass([note(m) for m in CH["Dm" if ts < 20.4 else "Bb"]] + [note(74 if ts < 20.4 else 70)], 0.4), ts, 0.5, 0.0, "music")
# ending: Dm ring
place(pad2([note(m) for m in [50, 62, 65, 69]], 1.3 + TAIL, 1.0, 2200), END, 1.0, 0.0, "music")
place(marimba(note(86), 1.2), END, 0.35, 0.0, "music"); place(bass808(note(38), 1.0), END, 0.6, 0.0, "music")
place(kick808(), END, 0.9, 0.0, "drum"); kick_times.append(END)
# pickup (0-1.2 s): bright marimba arpeggio, so the first second is not quiet
for k, m in enumerate([74, 81, 77, 86, 81, 89, 86, 81]):
    place(marimba(note(m), 0.5), k * S16, 0.5, (k % 2 - 0.5) * 0.5, "music")
place(pad2([note(m) for m in [50, 62, 65, 69]], 1.3, 1.0, 1800), 0.0, 1.0, 0.0, "music")

# sidechain
duck = np.ones(N); seg = int(0.3 * SR)
ds = 1.0 - 0.4 * np.exp(-(np.arange(seg) / SR) / 0.08)
for kt in kick_times:
    i = int(kt * SR); m = min(seg, N - i)
    if m > 0: duck[i:i + m] = np.minimum(duck[i:i + m], ds[:m])
M_L *= duck; M_R *= duck

# "muted speaker": 1.2-3.0 s the groove plays through a wall (lowpass), the Logo fader opens it
tt_all = np.arange(N) / SR
w_full = np.clip(1 - (tt_all - 1.15) / 0.1, 0, 1) + np.clip((tt_all - T["f1"]) / 0.3, 0, 1)
w_full = np.ones(N)
def muffle(x): return lowpass(x, 420, 4) * 0.95
for A in (M_L, M_R, D_L, D_R):
    A[:] = A * w_full + muffle(A) * (1 - w_full)
# tape-stop at the jam (4.25), silence until the unjam (5.4)
i0 = int(CUT0 * SR); L_ts = int(0.45 * SR); tq = np.arange(L_ts) / SR
pos = (tq - tq ** 2 / (2 * 0.45)) * SR
for A in (M_L, M_R, D_L, D_R):
    src = A[i0:i0 + int(0.3 * SR)].copy()
    ts_ = np.interp(pos, np.arange(len(src)), src) * np.clip((0.45 - tq) / 0.1, 0, 1)
    A[i0:i0 + L_ts] = ts_
    A[i0 + L_ts:int(CUT1 * SR)] = 0

# =============================== day SFX: DJ mixer ===============================
def fader_slide(dur=0.3, up=True):
    n = int(dur * SR); t = np.arange(n) / SR
    fc = np.geomspace(500, 2600, n) if up else np.geomspace(2600, 500, n)
    x = svf_band(rng.standard_normal(n), fc, 1.8); x /= np.max(np.abs(x)) + 1e-9
    return x * np.sin(np.pi * t / t[-1]) ** 0.7 * 0.45
def fader_stop():
    out = np.zeros(int(0.15 * SR)); a = thock(); b = tick(3200, 0.03, 0.8)
    out[:len(a)] += a; out[:len(b)] += b * 0.6
    return out
def needle_scratch(dur=0.42):
    n = int(dur * SR); t = np.arange(n) / SR
    fc = 700 * 2 ** (1.6 * np.sin(2 * np.pi * 5.0 * t))
    x = svf_band(rng.standard_normal(n), fc, 3.0); x /= np.max(np.abs(x)) + 1e-9
    return x * np.abs(np.sin(2 * np.pi * 5.0 * t)) ** 0.5 * np.exp(-t / 0.35) * 0.7
def crackle(dur, seed, rate=18):
    r = np.random.default_rng(seed); out = np.zeros(int(dur * SR) + 200); tt = 0.0
    while tt < dur:
        c = tick(r.uniform(1500, 5000), 0.006, r.uniform(0.2, 1.0)); i = int(tt * SR); out[i:i + len(c)] += c[:len(out) - i]
        tt += r.exponential(1.0 / rate)
    return lowpass(out, 6000) * 0.35
def stomp():
    out = thud(150, 55, 0.3) * 0.7; c = block_land(31)[:len(out)]; out[:len(c)] += c * 0.6
    return out
def grind(dur=0.35):  # jammed fader grinding
    n = int(dur * SR); t = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 300, 1500) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 34 * t)))
    return x * np.exp(-t / 0.25) * 0.5

# ---- platformer SFX (new) ----
def jump8(f0=520, dur=0.16):  # 8-bit jump: rising square sweep (no pitch drop)
    return chip8(f0, f0 * 2.2, dur, 0.5)
def coin8():  # 2-note square coin ting
    a = chip8(988, 988, 0.06, 0.5); b = chip8(1319, 1319, 0.22, 0.5)
    out = np.zeros(len(a) + len(b)); out[:len(a)] += a; out[len(a):] += b * np.exp(-np.arange(len(b)) / SR / 0.12)
    return out
def land_tap(seed):  # soft sneaker landing on a block: tap + click
    out = tap(200, 0.14) * 0.8; c = block_land(seed)[:len(out)]; out[:len(c)] += c * 0.4
    return out
def spike_hit():  # metallic spike clang + short noise
    n = int(0.5 * SR); t = np.arange(n) / SR
    ring = (np.sin(2 * np.pi * 1870 * t) + 0.6 * np.sin(2 * np.pi * 2730 * t)) * np.exp(-t / 0.09) * 0.35
    return ring + highpass(rng.standard_normal(n), 2500) * np.exp(-t / 0.02) * 0.4
def respawn():  # quick ascending 8-bit arpeggio with tremolo
    out = np.zeros(int(0.45 * SR))
    for k, f in enumerate([523, 659, 784, 1047, 1319]):
        b = chip8(f, f, 0.07, 0.4); i0 = int(k * 0.06 * SR); out[i0:i0 + len(b)] += b[:len(out) - i0]
    return out
def brick_drop(seed):  # brick lands: chunky thock + low thud
    out = thud(140, 60, 0.3) * 0.6; c = block_land(seed)[:len(out)]; out[:len(c)] += c * 0.9
    return out
def flag_fanfare():
    out = np.zeros(int(1.0 * SR))
    for k, (f, d) in enumerate([(784, .09), (988, .09), (1175, .09), (1568, .45)]):
        b = chip8(f, f, d, 0.45) * np.exp(-np.arange(int(d * SR)) / SR / max(d, .2))[:len(chip8(f, f, d, 0.45))]
        i0 = int(k * 0.09 * SR); out[i0:i0 + len(b)] += b
    return out
def fall_whoosh(dur=0.35):
    return soft_whoosh(dur, 2500, 400)
# ---- rocket SFX (new) ----
def beep(f=880, dur=0.16):  # countdown console beep
    n = int(dur * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * t) + 0.3 * np.sign(np.sin(2 * np.pi * f * t))) * np.clip(t / 0.005, 0, 1) * np.clip((dur - t) / 0.03, 0, 1)
    return lowpass(x, 5000) * 0.45
def sputter(dur=0.5):  # engine coughs: pulsed low noise bursts
    n = int(dur * SR); t = np.arange(n) / SR
    gate = (np.sin(2 * np.pi * 11 * t + 3 * np.sin(2 * np.pi * 3 * t)) > 0.2).astype(float)
    x = lowpass(rng.standard_normal(n), 700, 2) * gate
    return lowpass(x, 900) * np.exp(-t / 0.3) * 1.4
def roar(dur=1.6):  # liftoff: swelling rumble + crackle + rising whoosh
    n = int(dur * SR); t = np.arange(n) / SR
    env = np.clip(t / 0.08, 0, 1) * np.exp(-np.maximum(0, t - 0.5) / 0.45)
    low = lowpass(rng.standard_normal(n), 220, 2) * 3.0
    mid = bandpass(rng.standard_normal(n), 400, 2500) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 23 * t)))
    return (low + mid * 0.35) * env * 0.55
def rumble_rise(dur=0.4):
    n = int(dur * SR); t = np.arange(n) / SR
    return lowpass(rng.standard_normal(n), 300, 2) * (t / dur) ** 1.5 * 1.2
# ---- eye-test SFX (new) ----
def lens_click(seed):  # phoropter lens dial: crisp detent click + tiny ratchet + glassy ring
    r = np.random.default_rng(seed); n = int(0.4 * SR); t = np.arange(n) / SR
    out = highpass(r.standard_normal(n), 3000) * np.exp(-t / 0.004) * 0.9
    for k in range(3):
        i0 = int((0.018 + k * 0.016) * SR); c = tick(r.uniform(3800, 5200), 0.012, 0.5); out[i0:i0 + len(c)] += c[:n - i0]
    out += np.sin(2 * np.pi * 2900 * t) * np.exp(-t / 0.08) * 0.12
    return out
def focus_pull(dur=0.25, f0=300, f1=4200):  # blur -> sharp: band sweep up into a bright glint
    n = int(dur * SR); t = np.arange(n) / SR
    x = svf_band(rng.standard_normal(n), np.geomspace(f0, f1, n), 1.6); x /= np.max(np.abs(x)) + 1e-9
    return x * np.sin(np.pi * t / t[-1]) ** 0.6 * 0.4
def scan_beam(dur=0.7):  # lime scan over the chart: rising hum + shimmer
    n = int(dur * SR); t = np.arange(n) / SR; f = np.geomspace(220, 880, n); ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3.01 * ph)) * np.sin(np.pi * t / t[-1]) * 0.3
    return x
def knob_press():  # rubbery knob push: low thock + click
    out = thud(170, 70, 0.18) * 0.5; c = tick(2400, 0.02, 0.6); out[:len(c)] += c
    return out
# ---- washing-machine SFX (new) ----
def slosh(dur, seed, rate=3.0):  # water sloshing in the drum: swelling lowpassed noise waves
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    x = svf_band(r.standard_normal(n), 380 + 260 * np.sin(2 * np.pi * rate * t) ** 2, 1.2); x /= np.max(np.abs(x)) + 1e-9
    return x * (0.4 + 0.6 * np.abs(np.sin(np.pi * rate * t))) * np.clip(t / 0.1, 0, 1) * np.clip((dur - t) / 0.15, 0, 1) * 0.35
def spin_whir(dur, f0=60, f1=420):  # motor spin-up: rising hum + whine
    n = int(dur * SR); t = np.arange(n) / SR; f = np.geomspace(f0, f1, n); ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * 0.6 + 0.25 * np.sin(3 * ph) + 0.12 * np.sin(7.1 * ph) + lowpass(rng.standard_normal(n), 900) * 0.4
    return x * np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.12, 0, 1) * 0.45
def washer_beep(f=1568):
    return beep(f, 0.12) * 0.9
def tug(seed):  # rubbery fabric stretch + snap
    r = np.random.default_rng(seed); n = int(0.3 * SR); t = np.arange(n) / SR
    x = svf_band(r.standard_normal(n), np.geomspace(500, 1800, n), 4.0); x /= np.max(np.abs(x)) + 1e-9
    return x * np.sin(np.pi * t / t[-1]) * 0.45 + np.concatenate([np.zeros(n - len(tap(240, 0.1))), tap(240, 0.1)]) * 0.5
def bubbles(dur, seed, rate=16):  # soap bubble ticks (rising short sines)
    r = np.random.default_rng(seed); out = np.zeros(int(dur * SR) + 4000); tt = 0.0
    while tt < dur:
        f0 = r.uniform(700, 1600); m = int(0.04 * SR); q = np.arange(m) / SR
        b = np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f0 * 1.6, m)) / SR) * np.exp(-q / 0.012) * r.uniform(.2, .6)
        i = int(tt * SR); out[i:i + m] += b; tt += r.exponential(1.0 / rate)
    return out * 0.4
# ---- neon sign SFX (new) ----
def neon_hum(dur, f=100.0, bright=1.0):  # mains hum of a lit neon tube: 100 Hz + buzzy harmonics, slow wobble
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) + 0.3 * bright * np.sign(np.sin(2 * np.pi * 3 * f * t)) * 0.4
    x = lowpass(x, 1800) * (0.85 + 0.15 * np.sin(2 * np.pi * 3.3 * t))
    return x * np.clip(t / 0.03, 0, 1) * np.clip((dur - t) / 0.08, 0, 1) * 0.25
def flicker(dur, seed, rate=22):  # tube struggling to strike: gated buzz bursts + electric ticks
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    gate = np.zeros(n); tt = 0.0
    while tt < dur:
        ln = r.uniform(0.01, 0.05); i = int(tt * SR); gate[i:i + int(ln * SR)] = r.uniform(.4, 1.0); tt += r.exponential(1.0 / rate) + ln
    buzz = (np.sign(np.sin(2 * np.pi * 100 * t)) * 0.5 + bandpass(r.standard_normal(n), 2500, 7000) * 0.6)
    return lowpass(buzz * gate, 6000) * 0.45
def strike(seed):  # tube strikes: sharp electric snap + ping
    r = np.random.default_rng(seed); n = int(0.25 * SR); t = np.arange(n) / SR
    return highpass(r.standard_normal(n), 2000) * np.exp(-t / 0.006) * 0.9 + np.sin(2 * np.pi * r.uniform(1800, 2400) * t) * np.exp(-t / 0.05) * 0.2
def sparks(dur, seed, rate=30):  # crackling sparks from the loose wire
    r = np.random.default_rng(seed); out = np.zeros(int(dur * SR) + 4000); tt = 0.0
    while tt < dur:
        m = int(r.uniform(0.003, 0.012) * SR); q = np.arange(m) / SR
        c = highpass(r.standard_normal(m), 3000) * np.exp(-q / 0.003) * r.uniform(.3, 1.0)
        i = int(tt * SR); out[i:i + m] += c; tt += r.exponential(1.0 / rate)
    return out * 0.7
def contactor():  # big relay: heavy clunk + metallic ring + hum rise
    n = int(0.6 * SR); t = np.arange(n) / SR
    out = thud(110, 50, 0.6) * 0.7
    out += (np.sin(2 * np.pi * 820 * t) + 0.5 * np.sin(2 * np.pi * 1340 * t)) * np.exp(-t / 0.07) * 0.18
    out += highpass(rng.standard_normal(n), 1500) * np.exp(-t / 0.01) * 0.5
    return out
def stomp_metal(seed):
    out = thud(150, 60, 0.3) * 0.65; c = clank()[:len(out)]; out[:len(c)] += c * 0.35
    return out
# ---- plant / watering SFX (new) ----
def pour(dur, seed):  # water stream from the can: bubbly band noise + falling droplet plinks
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    x = svf_band(r.standard_normal(n), 900 + 500 * np.sin(2 * np.pi * 7 * t) ** 2, 1.4); x /= np.max(np.abs(x)) + 1e-9
    out = x * 0.22 * np.clip(t / 0.06, 0, 1) * np.clip((dur - t) / 0.1, 0, 1)
    tt = 0.02
    while tt < dur - 0.05:
        f0 = r.uniform(900, 1900); m = int(0.05 * SR); q = np.arange(m) / SR
        b = np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f0 * 1.5, m)) / SR) * np.exp(-q / 0.015) * r.uniform(.15, .4)
        i = int(tt * SR); out[i:i + m] += b[:max(0, min(m, n - i))]; tt += r.exponential(1 / 22)
    return out
def splash(seed):  # drops hit the soil: soft wet patter
    r = np.random.default_rng(seed); n = int(0.25 * SR); t = np.arange(n) / SR
    return lowpass(r.standard_normal(n), 2200) * np.exp(-t / 0.05) * 0.5
def grow(f0, f1, dur=0.35):  # leaf grows: rising airy sweep + soft pluck at the top (no pitch drop)
    n = int(dur * SR); t = np.arange(n) / SR
    x = svf_band(rng.standard_normal(n), np.geomspace(f0, f1, n), 3.0); x /= np.max(np.abs(x)) + 1e-9
    out = x * np.sin(np.pi * t / t[-1]) * 0.35
    ph = 2 * np.pi * np.cumsum(np.geomspace(f0 / 2, f1 / 4, n)) / SR
    out += np.sin(ph) * np.clip(t / 0.02, 0, 1) * np.exp(-t / 0.18) * 0.18
    return out
def rustle(seed, dur=0.3):  # leaves rustling: crackly highpassed noise grains
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    g = (r.random(n) < 0.004).astype(float); g = signal.lfilter([1], [1, -0.995], g)
    x = highpass(r.standard_normal(n), 2500) * (0.3 + g * 0.8)
    return x * np.sin(np.pi * t / t[-1]) * 0.35
def wind(dur=0.6, f0=300, f1=900):  # the cloud drifts in: breathy wind swell
    n = int(dur * SR); t = np.arange(n) / SR
    x = svf_band(rng.standard_normal(n), np.geomspace(f0, f1, n) * (1 + 0.15 * np.sin(2 * np.pi * 3 * t)), 2.0); x /= np.max(np.abs(x)) + 1e-9
    return x * np.sin(np.pi * t / t[-1]) ** 1.5 * 0.4
def puff(seed):  # soft cloud squash: muffled thump + air
    r = np.random.default_rng(seed); n = int(0.35 * SR); t = np.arange(n) / SR
    out = thud(120, 55, 0.35) * 0.55
    out += lowpass(r.standard_normal(n), 900) * np.exp(-t / 0.07) * 0.6
    return out
def poof():  # cloud bursts apart: airy burst + rising whoosh
    n = int(0.6 * SR); t = np.arange(n) / SR
    out = lowpass(rng.standard_normal(n), 1500) * np.exp(-t / 0.12) * 0.7
    w = soft_whoosh(0.5, 600, 4000); out[:len(w)] += w * 0.5
    return out
def grumble(dur=0.5):  # grumpy cloud: low wobbly growl
    n = int(dur * SR); t = np.arange(n) / SR; f = 95 + 15 * np.sin(2 * np.pi * 6 * t)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + lowpass(rng.standard_normal(n), 400) * 0.6
    return lowpass(x, 700) * np.sin(np.pi * t / t[-1]) * 0.4
def bloom():  # flower opens: bright ascending bell arpeggio
    out = np.zeros(int(1.4 * SR))
    for k, m in enumerate([74, 78, 81, 86, 90]):
        b = fm_bell(note(m), 0.9, 1.6, 3.0, 0.5); i0 = int(k * 0.05 * SR); out[i0:i0 + len(b)] += b[:len(out) - i0]
    return out
def can_clunk():  # tin can tips: hollow metallic tock
    n = int(0.3 * SR); t = np.arange(n) / SR
    out = (np.sin(2 * np.pi * 620 * t) + 0.6 * np.sin(2 * np.pi * 1490 * t)) * np.exp(-t / 0.06) * 0.25
    out += thud(160, 80, 0.3) * 0.4
    return out
# ---- gift box SFX (new) ----
def crinkle(seed, dur=0.3, rate=60):  # wrapping paper crinkle: dense crackle grains
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    g = (r.random(n) < rate / SR * 6).astype(float) * r.uniform(.3, 1, n); g = signal.lfilter([1], [1, -0.97], g)
    x = bandpass(r.standard_normal(n), 2500, 9000) * (0.15 + g)
    return x * np.sin(np.pi * t / t[-1]) * 0.5
def cardboard(seed):  # hollow cardboard box thump
    r = np.random.default_rng(seed); n = int(0.4 * SR); t = np.arange(n) / SR
    out = thud(150, 70, 0.4) * 0.6
    out += bandpass(r.standard_normal(n), 250, 1300) * np.exp(-t / 0.035) * 0.7
    return out
def sleigh(vel, seed):  # jingle bell shake: cluster of inharmonic metal pings
    r = np.random.default_rng(seed); n = int(0.25 * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for k in range(5):
        d = int(r.uniform(0, 0.03) * SR); f = r.uniform(4200, 7800)
        out[d:] += np.sin(2 * np.pi * f * t[:n - d]) * np.exp(-t[:n - d] / 0.05) * r.uniform(.4, 1)
    out += highpass(r.standard_normal(n), 6000) * np.exp(-t / 0.02) * 0.4
    return out * vel * 0.3
def popper():  # party popper: sharp crack + airy burst
    n = int(0.5 * SR); t = np.arange(n) / SR
    out = highpass(rng.standard_normal(n), 1200) * np.exp(-t / 0.01) * 0.9
    out += bandpass(rng.standard_normal(n), 800, 6000) * np.exp(-t / 0.12) * 0.35
    return out
def spring_up():  # nested box springs out: rising twangy spring (pitch goes UP)
    n = int(0.4 * SR); t = np.arange(n) / SR; f = np.geomspace(180, 700, n) * (1 + 0.08 * np.sin(2 * np.pi * 28 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return x * np.clip(t / 0.01, 0, 1) * np.exp(-t / 0.18) * 0.35
def bell_arp(notes, step=0.05):
    out = np.zeros(int(1.5 * SR))
    for k, m in enumerate(notes):
        b = fm_bell(note(m), 0.9, 1.6, 3.0, 0.5); i0 = int(k * step * SR); out[i0:i0 + len(b)] += b[:len(out) - i0]
    return out
# ---- sewing machine SFX (new) ----
def sew_rattle(dur=0.3, rate=26.0, seed=1):  # needle bar hammering: fast mechanical clicks over a small motor whir
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n); r = np.random.default_rng(seed)
    for i in range(int(dur * rate)):
        a = int(i / rate * SR); m = min(n - a, int(0.02 * SR))
        if m <= 0: break
        tt = np.arange(m) / SR
        out[a:a + m] += (np.sin(2 * np.pi * (1900 + r.uniform(-150, 150)) * tt) * 0.5 + highpass(r.standard_normal(m), 3000) * 0.6) * np.exp(-tt / 0.004)
    out += lowpass(signal.sawtooth(2 * np.pi * 120 * t), 900) * 0.12
    return out * np.clip(t / 0.01, 0, 1) * np.clip((dur - t) / 0.03, 0, 1) * 0.45
def thread_snap():  # thread breaks: tight twang that cuts off + snap + spool spin-down rattle
    n = int(0.8 * SR); t = np.arange(n) / SR
    tw = np.sin(2 * np.pi * np.cumsum(np.geomspace(1400, 300, n)) / SR) * np.exp(-t / 0.08) * 0.5
    out = tw + highpass(rng.standard_normal(n), 2500) * np.exp(-t / 0.01) * 0.9
    sp_ = sew_rattle(0.6, 14.0, 7); out[int(0.08 * SR):int(0.08 * SR) + len(sp_)] += sp_[:n - int(0.08 * SR)] * 0.6
    return out
def motor_idle(dur):  # sewing-machine motor idling under the hook
    n = int(dur * SR); t = np.arange(n) / SR
    x = lowpass(signal.sawtooth(2 * np.pi * 95 * t) + 0.5 * np.sin(2 * np.pi * 190 * t), 700)
    return x * (0.75 + 0.25 * np.sin(2 * np.pi * 4 * t)) * np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.2, 0, 1) * 0.15
def scissor_snip():  # two blades closing: two short metallic scrapes
    out = np.zeros(int(0.2 * SR))
    for k, a in enumerate((0.0, 0.07)):
        m = int(0.05 * SR); tt = np.arange(m) / SR; i = int(a * SR)
        out[i:i + m] += bandpass(rng.standard_normal(m), 3000 + k * 1500, 9000) * np.exp(-tt / 0.012) * 0.8
    return out
# ---- battery / charger SFX (kept helpers) ----
def charge_zip(dur=0.2, f0=300, f1=2400):  # pulse runs along the cable: rising buzzy zip
    n = int(dur * SR); t = np.arange(n) / SR; f = np.geomspace(f0, f1, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = signal.sawtooth(ph) * 0.5 + np.sin(ph) * 0.5
    x = bandpass(x, 200, 6000) * (0.6 + 0.4 * np.sin(2 * np.pi * 60 * t))
    return x * np.clip(t / 0.01, 0, 1) * np.clip((dur - t) / 0.03, 0, 1) * 0.4
def cell_charge(dur=0.28, f0=600, f1=1800):  # cell fills: stepped rising square chirp (charge meter)
    n = int(dur * SR); t = np.arange(n) / SR; steps = 7
    f = f0 * (f1 / f0) ** (np.floor(t / dur * steps) / (steps - 1))
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5
    return lowpass(x, 5000) * np.clip((dur - t) / 0.02, 0, 1) * 0.25
def btn_press(seed):  # chunky plastic charger button: low thock + click
    return thock() * 0.8 + np.pad(click(), (0, max(0, len(thock()) - len(click()))))[:len(thock())] * 0.6
def fuse_pop():  # fuse blows: sharp electric crack + sizzling crackle + low thump
    n = int(0.9 * SR); t = np.arange(n) / SR
    out = highpass(rng.standard_normal(n), 2000) * np.exp(-t / 0.012) * 1.0
    out[:len(thud(90, 40, 0.5))] += thud(90, 40, 0.5)[:n] * 0.6
    out += sparks(0.9, 7, 40)[:n] * 0.6
    return out
def hum_bed(dur, f=50.0):  # transformer hum under the hook
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * h * t) / h for h in (1, 2, 3, 4, 6))
    return lowpass(x, 600) * (0.7 + 0.3 * np.sin(2 * np.pi * 1.3 * t)) * np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.2, 0, 1) * 0.2
def powerup(dur=0.7):  # full charge: rising whine into a bright shimmer
    n = int(dur * SR); t = np.arange(n) / SR; f = np.geomspace(200, 3200, n)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * signal.sawtooth(2 * np.pi * np.cumsum(f * 1.5) / SR)
    return lowpass(x, 7000) * (t / dur) ** 1.5 * np.clip((dur - t) / 0.03, 0, 1) * 0.3
CD = (3.0, 3.4, 3.8)
# electric ticks on 8ths from the first press, off in the silence / gap
for i in range(int((22.8 - 3.0) / (2 * S16))):
    tt = 3.0 + i * 2 * S16
    if silent(tt) or in_rng(tt, GAP): continue
    place(digi_tick(1900 if i % 2 == 0 else 1500, 0.025), tt, 0.1, 0.45, "drum")
# ---- car wash SFX (new) ----
def ignite(seed=0):  # pressure-washer burst: valve click + bright water jet swelling in (high band noise) + body
    r = np.random.default_rng(seed); n = int(0.55 * SR); t = np.arange(n) / SR
    fc = 1800 + 3200 * (1 - np.exp(-t / 0.05))
    x = svf_band(r.standard_normal(n), fc, 0.5); x /= np.max(np.abs(x)) + 1e-9
    out = x * np.clip(t / 0.015, 0, 1) * np.exp(-t / 0.25) * 0.55
    b = thud(140, 80, 0.25) * 0.35; out[:len(b)] += b
    c = tick(3600, 0.012, 0.9); out[:len(c)] += c
    return out
def flame_roar(dur, seed=1):  # water spraying on the panel: hiss + splatter droplets
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    x = bandpass(r.standard_normal(n), 2500, 9000) * (0.85 + 0.15 * np.sin(2 * np.pi * 11 * t)); x /= np.max(np.abs(x)) + 1e-9
    out = x * 0.3 * np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.12, 0, 1)
    for k in range(int(dur * 25)):
        i = int(r.uniform(0, dur) * SR); d = tick(r.uniform(1800, 4200), 0.02, r.uniform(.3, .7)); out[i:i + len(d)] += d[:max(0, n - i)] * 0.5
    return out
def flame_out():  # water cuts off: hose sputter (3 coughs) + gurgle + valve clank
    n = int(0.6 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for k, d in enumerate((0.0, 0.1, 0.22)):
        m = int(0.07 * SR); i = int(d * SR); seg = highpass(rng.standard_normal(m), 1500) * np.exp(-np.arange(m) / SR / 0.025) * (0.6 - k * 0.15)
        x[i:i + m] += seg
    g = np.sin(2 * np.pi * np.cumsum(300 + 120 * np.sin(2 * np.pi * 23 * t)) / SR) * np.exp(-((t - 0.38) / 0.08) ** 2) * 0.25; x += g
    c = clank()[:n]; x[int(0.3 * SR):int(0.3 * SR) + len(c)] += c[:n - int(0.3 * SR)] * 0.4
    return x
def oven_ding():  # squeaky-clean: rubber squeak glide + bright double ding
    out = np.zeros(int(1.4 * SR)); a = fm_bell(2637, 1.0, 1.4, 3.0)
    for i, d in enumerate((0.12, 0.28)): out[int(d * SR):int(d * SR) + len(a)] += a[:len(out) - int(d * SR)] * (0.55, 0.8)[i]
    sq = glide(1400, 2600, 0.14, 0.35); out[:len(sq)] += sq
    return out
def timer_ticks(dur, rate=6.0):  # slow drips into a bucket under the hook
    out = np.zeros(int(dur * SR) + 4000); k = 0
    while k / rate < dur:
        f = (1200, 1500, 1100, 1350)[k % 4]; d = glide(f * 0.8, f * 1.6, 0.05, 0.6); i = int(k / rate * SR); out[i:i + len(d)] += d; k += 1
    return out * 0.5
# ---- photo darkroom SFX (new) ----
def shutter(seed=0):  # camera shutter: two-blade click-clack + tiny mechanical rattle
    r = np.random.default_rng(seed); n = int(0.2 * SR); out = np.zeros(n)
    for d, f, a in ((0.0, 3800, 0.9), (0.055, 2600, 0.7)):
        m = int(0.03 * SR); i = int(d * SR); seg = bandpass(r.standard_normal(m), f * 0.6, f * 1.6) * np.exp(-np.arange(m) / SR / 0.006) * a
        out[i:i + m] += seg
    b = thud(220, 120, 0.08) * 0.3; out[:len(b)] += b[:n]
    return out
def flash_charge(dur=0.4):  # flash capacitor charging: rising thin whine
    n = int(dur * SR); t = np.arange(n) / SR; f = 2200 + 6000 * (t / dur) ** 1.5
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.18 * np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.03, 0, 1)
def ignite(seed=0):  # shutter + flash burst (bright noise snap)
    r = np.random.default_rng(seed + 9); n = int(0.4 * SR); t = np.arange(n) / SR
    x = highpass(r.standard_normal(n), 3000) * np.exp(-t / 0.05) * 0.45
    sh = shutter(seed); x[:len(sh)] += sh
    return x
def flame_roar(dur, seed=1):  # print developing: soft tray slosh + rising shimmer
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    x = bandpass(r.standard_normal(n), 400, 1800) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t)); x /= np.max(np.abs(x)) + 1e-9
    out = x * 0.25 * np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.12, 0, 1)
    g = glide(1200, 2400, dur, 0.15); out[:len(g)] += g[:n]
    return out
def flame_out():  # film jams: winder ratchet that grinds and stops + clank
    n = int(0.6 * SR); x = np.zeros(n)
    for k in range(7):
        c = tick(1800 - k * 120, 0.02, 0.8 - k * 0.08); i = int((k * 0.045 + k * k * 0.004) * SR); x[i:i + len(c)] += c[:max(0, n - i)]
    g = grind(0.3)[:n]; i = int(0.2 * SR); x[i:i + len(g)] += g[:n - i] * 0.6
    c = clank()[:n]; i = int(0.42 * SR); x[i:i + len(c)] += c[:n - i] * 0.4
    return x
def oven_ding():  # photo ready: shutter + bright double ding
    out = np.zeros(int(1.4 * SR)); a = fm_bell(2637, 1.0, 1.4, 3.0)
    for i, d in enumerate((0.12, 0.28)): out[int(d * SR):int(d * SR) + len(a)] += a[:len(out) - int(d * SR)] * (0.55, 0.8)[i]
    sh = shutter(5); out[:len(sh)] += sh * 0.6
    return out
def timer_ticks(dur, rate=4.0):  # darkroom timer ticking under the hook
    out = np.zeros(int(dur * SR) + 4000); k = 0
    while k / rate < dur:
        d = tick((2400, 1900)[k % 2], 0.025, 0.9); i = int(k / rate * SR); out[i:i + len(d)] += d; k += 1
    return out * 0.5
# ---- maze SFX (new) ----
def footsteps(dur, seed, rate=7.0, f=900):  # little sneaker steps: soft taps alternating L/R
    n = int(dur * SR); out = np.zeros(n); r = np.random.default_rng(seed)
    for k in range(int(dur * rate)):
        i = int(k / rate * SR + r.uniform(0, 0.01) * SR); L_ = int(0.05 * SR)
        if i + L_ >= n: break
        tt = np.arange(L_) / SR
        g = (0.7 + 0.3 * (k % 2)) * np.exp(-tt / 0.012)
        out[i:i + L_] += bandpass(r.standard_normal(L_), f * (0.9 + 0.2 * (k % 2)), f * 3, 2) * g * 0.8 + np.sin(2 * np.pi * 160 * tt) * np.exp(-tt / 0.02) * 0.5
    return out
def path_draw(dur=0.28, f0=500, f1=2400):  # lime path draws: bright rising marker squeak + zip
    n = int(dur * SR); tt = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (tt / dur); ph = 2 * np.pi * np.cumsum(f) / SR
    tone = (np.sin(ph) + 0.3 * np.sign(np.sin(ph * 2))) * np.minimum(1, tt / 0.02) * np.exp(-tt / (dur * 0.8)) * 0.35
    return tone + marker(dur) * 0.6
def ignite(seed=0):  # path segment drawn + checkpoint flag snap
    return np.concatenate([path_draw(0.26, 500 + 120 * (seed % 4), 2200 + 200 * (seed % 4)), np.zeros(int(0.05 * SR))])
def flame_roar(dur, seed=1):  # customer walks along the path
    return footsteps(dur, seed, 9.0)
def wall_rise():  # brick wall shoots up: stone grind + heavy thud + rubble
    g = gravel(0.35) * 0.8
    out = np.zeros(int(0.9 * SR)); out[:len(g)] += g
    th = thud(110, 38, 0.7); i = int(0.12 * SR); out[i:i + len(th)] += th[:len(out) - i] * 1.2
    c = crumble(0.6); out[i:i + len(c)] += c[:len(out) - i] * 0.35
    return out
def flame_out(): return wall_rise()
def oven_ding():  # exit reached: double 8-bit coin + bright ding
    a = coin8(); b = fm_bell(2093, 0.8, 1.5, 2.0, 0.6)
    out = np.zeros(int(0.9 * SR)); out[:len(a)] += a * 0.6; i = int(0.12 * SR); out[i:i + len(b)] += b[:len(out) - i]
    return out
def timer_ticks(dur, rate=3.2):  # lost wandering footsteps under the hook (slow, hesitant)
    return footsteps(dur, 77, rate, 700)
def flash_charge(dur=0.4): return glide(300, 900, dur, 0.25)
# ---- bowling SFX (new) ----
def ball_roll(dur, seed=1):  # heavy ball rolling down wooden lane: low rumble with board-seam ticks, swelling
    r = np.random.default_rng(seed); n = int(dur * SR); tt = np.arange(n) / SR
    rum = lowpass(r.standard_normal(n), 260, 2) * 2.2 * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * tt))
    out = rum * np.minimum(1, tt / 0.05) * (0.6 + 0.4 * tt / dur)
    k = 0.0
    while k < dur:
        c = tick(r.uniform(700, 1100), 0.015, 0.35); i = int(k * SR); out[i:i + len(c)] += c[:max(0, n - i)]; k += 0.045
    return out * 0.6
def pin_crash(seed, n_pins=2):  # pins scatter: hollow wooden clacks + rattle + low thump
    r = np.random.default_rng(seed); n = int(0.8 * SR); tt = np.arange(n) / SR
    out = np.zeros(n); th = thud(150, 60, 0.4)[:n]; out[:len(th)] += th * 0.5
    for k in range(5 + 4 * n_pins):
        f = r.uniform(900, 2200); m = int(0.09 * SR); q = np.arange(m) / SR
        c = (np.sin(2 * np.pi * f * q) + 0.5 * np.sin(2 * np.pi * f * 2.76 * q)) * np.exp(-q / 0.02) * r.uniform(.3, .9)
        c += bandpass(r.standard_normal(m), 1500, 6000) * np.exp(-q / 0.006) * 0.6
        i = min(int((r.exponential(0.06) + (0 if k < 3 else r.uniform(0, 0.35))) * SR), n - m - 1); out[i:i + m] += c
    return out * 0.7
def ball_bonk():  # ball bounces off the stubborn pin: hollow bonk + wobble rattle
    n = int(0.7 * SR); tt = np.arange(n) / SR
    out = bonk()[:n] * 1.0 if len(bonk()) else np.zeros(n)
    out = np.pad(out, (0, max(0, n - len(out))))[:n]
    wob = np.sin(2 * np.pi * 1300 * tt) * np.exp(-tt / 0.3) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * tt))) * 0.15
    return out + wob
def strike_fanfare():  # STRIKE: big pin explosion + bright ascending bells
    out = np.zeros(int(1.5 * SR)); a = pin_crash(77, 4) * 1.2; out[:len(a)] += a
    b = bell_arp([74, 78, 81, 86, 90, 93]); i = int(0.06 * SR); out[i:i + len(b)] += b[:len(out) - i] * 0.8
    return out
def lane_hum(dur):  # bowling-alley ambience under the hook: distant rolling + soft murmur
    n = int(dur * SR); tt = np.arange(n) / SR
    x = lowpass(rng.standard_normal(n), 400, 2) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * tt))
    return x * np.minimum(1, tt / 0.05) * np.minimum(1, (dur - tt) / 0.3) * 0.35
# ---- memory-card SFX (new) ----
def card_flip(seed, bright=1.0):  # stiff card flicked over: papery snap + air flick
    r = np.random.default_rng(seed); n = int(0.14 * SR); tt = np.arange(n) / SR
    x = bandpass(r.standard_normal(n), 1800, 9000) * np.exp(-tt / 0.012) * 1.2
    x += bandpass(r.standard_normal(n), 500, 2500) * np.exp(-((tt - 0.05) / 0.02) ** 2) * 0.5
    x += np.sin(2 * np.pi * r.uniform(900, 1300) * bright * tt) * np.exp(-tt / 0.01) * 0.4
    return x
def card_slide(dur, seed):  # card sliding across felt
    r = np.random.default_rng(seed); n = int(dur * SR); tt = np.arange(n) / SR
    return bandpass(r.standard_normal(n), 2500, 7000) * np.sin(np.pi * tt / dur) ** 2 * 0.5
def riffle(dur=0.4, seed=5):  # quick deck riffle
    r = np.random.default_rng(seed); out = np.zeros(int((dur + 0.15) * SR)); k = 0.0
    while k < dur:
        c = card_flip(int(k * 1000) + seed, 1.3) * r.uniform(.3, .7); i = int(k * SR); out[i:i + len(c)] += c; k += r.uniform(0.018, 0.032)
    return out
def match_ding(f):  # pair found: two bright bells a fifth apart
    a = fm_bell(f, 0.7, 1.4, 2.0, 0.7); b = fm_bell(f * 1.5, 0.8, 1.4, 2.0, 0.7)
    out = np.zeros(int(0.95 * SR)); out[:len(a)] += a; i = int(0.07 * SR); out[i:i + len(b)] += b[:len(out) - i]
    return out
FLIPS = [(0.45, 0), (0.48, 1), (0.51, 2), (0.54, 3), (0.57, 4), (0.6, 5), (0.63, 6), (0.66, 7)]
# ---- day timeline
sp(boom(0.8), 0.02, 0.3); sp(riffle(0.35, 2), 0.0, 0.45, -0.2)
for k in range(4):
    sp(glass([1568, 1397, 1319, 1175][k], 0.25), 0.12 + k * 0.08, 0.1, (k - 1.5) * 0.3)
for w, k in FLIPS: sp(card_flip(30 + k), w, 0.4, (k % 4 - 1.5) * 0.25)
for k, w in enumerate([.75, 1.05, 1.35, 1.65, 1.95, 2.25]):
    sp(card_slide(0.28, 50 + k), w, 0.45, (-0.3, 0.3)[k % 2]); sp(tick(1800, 0.03, 0.5), w + 0.27, 0.25)
sp(hop(0.3), T["curIn"], 0.22, -0.4); sp(land_tap(1), 1.4, 0.45, -0.1)
TAPS = [2.7, 3.0, 3.3, 3.6, 3.9, 4.2, 5.1, 5.4, 5.7, 6.0]
for k, w in enumerate(TAPS):
    sp(hop(0.2), w - 0.22, 0.14, 0.1); sp(snap(), w, 0.22); sp(card_flip(60 + k), w + 0.02, 0.7, (k % 2 - 0.5) * 0.4)
sp(match_ding(1047), 3.2, 0.35, -0.3); sp(sparkle(6, 0.3, 0.6), 3.22, 0.2)
sp(match_ding(1175), 3.8, 0.35, 0.2); sp(sparkle(6, 0.3, 0.6), 3.82, 0.2)
# mismatch: music stops
sp(buzz_wrong(0.35), T["jam"] + 0.0, 0.45, 0.3); sp(glass(900, 0.3), T["jam"] + 0.05, 0.12, 0.3)
sp(hop(0.24), 4.55, 0.2, 0.1); sp(land_tap(3), 4.78, 0.4)
sp(card_flip(90), 4.8, 0.6, -0.2); sp(card_flip(91), 4.82, 0.6, 0.3)
sp(match_ding(1319), 5.6, 0.4, -0.1); sp(sparkle(8, 0.3, 0.7), 5.62, 0.25)
# last pair: all found
sp(riser(0.3), 5.9, 0.2)
sp(match_ding(1568), 6.2, 0.45); sp(boom(1.2), 6.2, 0.5); sp(riffle(0.45, 9), 6.22, 0.35)
for j, m in enumerate([74, 78, 81, 86, 90]): sp(fm_bell(note(m), 0.6, 1.4, 2.0, 0.6), 6.22 + j * 0.06, 0.18, (j - 2) * 0.2)
sp(shimmer_up(0.5), 6.25, 0.25); sp(sparkle(12, 0.5, 0.9), 6.3, 0.3)
sp(swipe(0.3, 1500, 6000, 0.6), 6.25, 0.15); sp(glass(3136, 0.4), 6.25, 0.2)
sp(hop(0.3), 6.45, 0.22, 0.4)
# tags fly into the phone
for k in (0, 2, 3, 6): sp(zap(0.08), T["fill"][k] - 0.42, 0.1, (-0.3, 0.3)[k % 2]); sp(soft_whoosh(0.4, 600, 3500), T["fill"][k] - 0.42, 0.15, (-0.3, 0.3)[k % 2])
# chips fly into the phone and land as blocks
sp(soft_whoosh(0.4, 500, 3000), T["ph"], 0.2)
for k, f in enumerate(T["fill"]):
    sp(thock(), f, 0.38, (k % 3 - 1) * 0.3); sp(glass([2349, 2794, 3136, 3520, 4186, 4699, 5274][k], 0.25), f + 0.2, 0.12)
# lime wave paints the site
sp(shimmer_up(T["wave1"] - T["wave0"] + 0.1), T["wave0"], 0.32)
sp(swipe(0.8, 900, 7000, 0.8), T["wave0"], 0.2)
sp(boom(0.9), T["wave1"], 0.45); sp(sparkle(10, 0.5, 0.8), T["wave1"] + 0.05, 0.3)
for k in range(5): sp(glass([2349, 2794, 3520, 4186, 4699][k], 0.35), T["wave1"] + 0.2 + k * 0.2, 0.15, (k - 2) * 0.2)
for w in (T["wave1"] + 0.1, T["wave1"] + 0.55): sp(hop(0.25), w, 0.15, 0.4)
# order
sp(hop(0.25), T["size"] - 0.42, 0.22, -0.2); sp(snap(), T["size"], 0.3, -0.2); sp(marimba(note(81), 0.5), T["size"] + 0.02, 0.25, -0.2)
sp(hop(0.25), T["btn"] - 0.42, 0.22)
sp(snap(), T["btn"], 0.35); sp(glass(3520, 0.4), T["btn"], 0.25); sp(sparkle(12, 0.4, 0.9), T["btn"] + 0.02, 0.35)
for j, m in enumerate([74, 77, 81, 86]): sp(marimba(note(m), 0.6), T["toast"] + j * 0.06, 0.28, (j - 1.5) * 0.2)
sp(hop(0.3), T["toast"] + 0.05, 0.22, 0.3)
# lime gifts = new orders
for k, w in enumerate(T["planes"]):
    sp(fall_whistle(0.4), w - 0.4, 0.2, (-0.4, 0.4, 0.0)[k])
    sp(thock(), w, 0.35); sp(hop(0.25), w, 0.15, 0.4); sp(soft_whoosh(0.3, 3000, 900), w - 0.12, 0.15); sp(glass([2637, 3136, 3520][k], 0.3), w + 0.03, 0.22)
    for j, m in enumerate([(81, 86), (84, 88), (86, 93)][k]): sp(marimba(note(m), 0.5), w + j * 0.07, 0.3, (-0.3, 0.3, 0)[k])
# riser and drop
sp(hop(0.3), T["outro0"], 0.3, -0.5)
sp(riser(0.6), T["drop"] - 0.6, 0.3); sp(jump8(400, 0.3), T["drop"] - 0.32, 0.2)
sp(boom(1.2), T["drop"], 0.75); sp(crash(1.6), T["drop"], 0.25)
sp(boom(1.0), T["t6b"], 0.55); sp(snap(), T["t6b"], 0.25)
sp(swipe(0.75, 2000, 9500, 0.8), T["sweep"], 0.16, -0.3)
sp(soft_whoosh(0.5, 3000, 300), T["s6_out"], 0.22)
# outro: cursor jumps into the logo
sp(reverse_swell(0.4), T["tile"] - 0.4, 0.22)
sp(boom(1.0), T["tile"], 0.6)
sp(hop(0.3), T["cur0"], 0.35, 0.2)
sp(shimmer_up(T["wave2_1"] - T["wave2_0"] + 0.1), T["wave2_0"], 0.18, -0.2)
sp(snap(), T["click2"], 0.35); sp(glass(3520, 0.4), T["click2"], 0.25)
sp(sparkle(10, 0.3, 0.8), T["click2"] + 0.02, 0.35, -0.1)
for i in range(9):
    sp(thock(), T["wm"] + i * 0.06, 0.28, (i - 4) * 0.06)
sp(soft_whoosh(0.3, 1500, 6500), T["cta1"], 0.16)
sp(soft_whoosh(0.3, 1500, 7000), T["cta2"], 0.18)
# ------------------------------ reverb on sfx -----------------------------
def make_ir(seed, tau=0.32):
    r = np.random.default_rng(seed)
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    ir = lowpass(r.standard_normal(n) * np.exp(-t / tau), 6000)
    ir[:int(0.012 * SR)] = 0
    return ir / np.sqrt(np.sum(ir ** 2))

S_L = S_L + signal.fftconvolve(S_L, make_ir(1))[:N] * 0.17
S_R = S_R + signal.fftconvolve(S_R, make_ir(2))[:N] * 0.17
M_L = M_L + signal.fftconvolve(M_L, make_ir(3, 0.5))[:N] * 0.08
M_R = M_R + signal.fftconvolve(M_R, make_ir(4, 0.5))[:N] * 0.08

# ------------------------------ final mix ---------------------------------
MUSIC_GAIN, DRUM_GAIN = 1.0, 0.85
L = S_L + M_L * MUSIC_GAIN + D_L * DRUM_GAIN
R = S_R + M_R * MUSIC_GAIN + D_R * DRUM_GAIN
t_all = np.arange(N) / SR
env = np.clip(t_all / 0.1, 0, 1) * np.clip((DURATION - t_all) / 1.2, 0, 1)
L *= env; R *= env
L = highpass(L, 35, 1); R = highpass(R, 35, 1)
peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
L /= peak; R /= peak
L = np.tanh(1.5 * L * 0.9) / np.tanh(1.5) * 0.92
R = np.tanh(1.5 * R * 0.9) / np.tanh(1.5) * 0.92

n_out = int(DURATION * SR)
out = np.stack([L[:n_out], R[:n_out]], axis=1)
dest = os.path.join("/tmp/claude-0/-home-claude-buildwave-media/7350b07a-6f08-53b7-855d-fc84f94d414f/scratchpad", "vid_audio.wav")
wavfile.write(dest, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
print("wrote", dest, "sec", round(n_out / SR, 2), "kicks", len(kick_times))
