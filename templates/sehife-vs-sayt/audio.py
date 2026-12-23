"""Audio for "Yalnız səhifə, yoxsa sayt?" (2026-12-23). NO beat, nothing on a grid.
Music: rubato FM electric piano (tine Rhodes colour, rolled chords + free melody) + warm bowed cello-like bass + music-box twinkles,
D major with Mixolydian C-natural colour, warm/relaxed; the 1 a.m. round drops to a hushed B minor; a soft string pad swells into the tagline.
SFX: barber-scissor snips on each new question, airy DM 'send' breaths, uneven muted typing taps, dull felt knocks + clock tick-tock for the
page's failures, glassy UI 'tinks' for site taps, paper swishes for scrolls, shop door bell for bookings, wooden pin thunk + rising route shimmer,
night wind, low tape-free swoosh for the page phone leaving, shimmer + glockenspiel run for the lime wave."""
import os, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import T, DURATION

SR = 44100
TAIL = 1.5
N = int((DURATION + TAIL) * SR)
rng = np.random.default_rng(1223)
S = np.zeros((2, N)); M = np.zeros((2, N))


def place(sig, t, gain=1.0, pan=0.0, bus=None):
    bus = S if bus is None else bus
    i = int(round(t * SR))
    if i >= N or i < 0:
        return
    n = min(len(sig), N - i)
    th = (pan + 1) * np.pi / 4
    bus[0, i:i + n] += sig[:n] * gain * np.cos(th)
    bus[1, i:i + n] += sig[:n] * gain * np.sin(th)


def lp(x, fc, o=2):
    b, a = signal.butter(o, min(fc, SR * .45) / (SR / 2), 'low'); return signal.lfilter(b, a, x)


def hp(x, fc, o=2):
    b, a = signal.butter(o, fc / (SR / 2), 'high'); return signal.lfilter(b, a, x)


def bp(x, lo, hi, o=2):
    b, a = signal.butter(o, [lo / (SR / 2), min(hi, SR * .45) / (SR / 2)], 'band'); return signal.lfilter(b, a, x)


def mf(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tt(d):
    return np.arange(int(d * SR)) / SR


# ------------------------------ instruments ------------------------------
def epiano(m, dur=2.5, vel=1.0):
    f = mf(m); t = tt(dur + 0.6)
    env = np.exp(-t / (1.1 + 40 / f)) * np.minimum(1, t / 0.004)
    rel = np.clip((dur + 0.6 - t) / 0.6, 0, 1)
    idx = 1.6 * vel * np.exp(-t / 0.35)
    mod = np.sin(2 * np.pi * f * t) * idx
    body = np.sin(2 * np.pi * f * t + mod)
    tine = np.sin(2 * np.pi * f * 7.0 * t) * np.exp(-t / 0.05) * 0.18 * vel
    trem = 1 + 0.06 * np.sin(2 * np.pi * 4.3 * t + rng.uniform(0, 6))
    return (body + tine) * env * rel * trem * vel * 0.32


def cello(m, dur=3.0, vel=1.0):
    f = mf(m); t = tt(dur + 0.8)
    vib = 1 + 0.003 * np.sin(2 * np.pi * 5.1 * t) * np.minimum(1, t / 0.8)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    x = sum(np.sin(k * ph) / k * (0.9 ** k) for k in range(1, 9))
    env = np.minimum(1, t / 0.45) * np.clip((dur + 0.8 - t) / 0.8, 0, 1)
    return lp(x, 900) * env * vel * 0.22


def pad(ms, dur=3.0, vel=1.0, cut=1600, att=1.0):
    t = tt(dur + 1.2); out = np.zeros(len(t))
    for m in ms:
        for d in (-0.08, 0.0, 0.07):
            f = mf(m + d)
            out += signal.sawtooth(2 * np.pi * f * t + rng.uniform(0, 6)) * 0.33
    env = np.minimum(1, t / att) ** 1.5 * np.clip((dur + 1.2 - t) / 1.2, 0, 1)
    return lp(out, cut) * env * vel * 0.06


def mbox(m, vel=1.0, dur=1.2):
    f = mf(m); t = tt(dur)
    x = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t / 0.12) + 0.2 * np.sin(2 * np.pi * f * 4.2 * t) * np.exp(-t / 0.06)
    return x * np.exp(-t / 0.42) * np.minimum(1, t / 0.002) * vel * 0.2


def roll(notes, t0, dur, vel=0.8, spread=0.05):
    for k, m in enumerate(notes):
        place(epiano(m, dur - k * spread, vel * rng.uniform(0.85, 1.0)), t0 + k * spread * rng.uniform(0.7, 1.4), pan=-0.3 + 0.6 * k / max(1, len(notes) - 1), bus=M)


# ------------------------------ music ------------------------------
# (time, bass, chord, dur)
CH = [(0.0, 38, [57, 61, 64, 66], 2.8), (2.7, 43, [55, 59, 62, 66], 2.3), (4.95, 40, [55, 59, 62, 66], 1.75),
      (6.6, 42, [57, 62, 64, 69], 1.95), (8.5, 43, [57, 59, 62, 67], 1.9), (10.4, 35, [57, 62, 66], 1.7),
      (12.05, 36, [55, 62, 64, 67], 1.75), (13.8, 35, [54, 62, 64], 1.3), (15.0, 31, [54, 59, 62, 66], 2.0),
      (17.0, 33, [57, 62, 64], 0.25), (17.2, 38, [57, 62, 66, 69], 1.4), (18.55, 43, [59, 62, 66, 69], 2.1), (20.6, 38, [57, 61, 64, 66, 69], 3.4)]
for i, (t0, b, ch, d) in enumerate(CH):
    night = 13.8 <= t0 < 17.0
    roll(ch, t0 + (0.0 if t0 == 0 else rng.uniform(-0.04, 0.03)), d + 0.6, vel=0.55 if night else 0.8, spread=0.07 if night else 0.045)
    place(cello(b + 12 if b < 36 else b, d + 0.3, 0.85 if not night else 0.6), max(0, t0 - 0.02), bus=M)
# free melody (time, midi, dur, vel)
MEL = [(0.35, 74, .7, .8), (0.95, 76, .5, .7), (1.4, 78, 1.1, .85), (3.05, 79, .6, .7), (3.6, 78, .45, .6), (4.15, 76, .9, .75),
       (5.25, 74, .6, .6), (5.75, 71, .9, .55), (6.95, 73, .5, .7), (7.35, 74, .5, .7), (7.9, 76, .9, .8), (8.75, 78, .5, .8), (9.15, 79, 1.0, .85),
       (10.75, 78, .6, .65), (11.25, 74, .5, .6), (11.75, 81, 1.0, .8), (12.4, 79, .45, .65), (12.85, 76, .9, .6),
       (14.2, 74, .9, .45), (15.05, 73, .6, .45), (15.55, 71, 1.2, .5), (16.4, 69, .5, .45),
       (17.35, 78, .6, .9), (17.75, 81, .55, .9), (18.2, 83, 1.2, 1.0), (19.0, 81, .5, .8), (19.45, 78, .5, .75), (19.95, 76, .9, .7),
       (20.9, 78, .6, .7), (21.4, 81, .6, .7), (22.3, 85, 1.6, .75)]
for t0, m, d, v in MEL:
    place(epiano(m, d + 0.4, v), t0, pan=0.15, bus=M)
# music-box twinkles (sparse, uneven)
for t0, m in [(1.9, 90), (2.3, 86), (5.9, 83), (9.6, 86), (9.85, 90), (12.6, 88), (18.0, 86), (18.15, 90), (18.3, 93), (18.45, 98), (22.9, 93), (23.2, 98)]:
    place(mbox(m, 0.8), t0 + rng.uniform(-0.02, 0.02), pan=rng.uniform(-.5, .5), bus=M)
# soft strings: under the whole tagline + outro, swelling
place(pad([50, 57, 62, 66, 69], 3.3, 1.0, 1800, 1.2), 16.9, bus=M)
place(pad([43, 59, 62, 66, 71], 2.2, 0.9, 1700, 0.5), 18.55, bus=M)
place(pad([50, 57, 61, 64, 69], 3.3, 0.8, 1500, 0.6), 20.6, bus=M)
place(pad([50, 57, 62, 66], 2.8, 0.55, 1300, 0.3), 0.0, bus=M)

# ------------------------------ SFX ------------------------------
def noise(d):
    return rng.standard_normal(int(d * SR))


def snip():
    out = np.zeros(int(0.3 * SR))
    for k, dt in enumerate([0.0, 0.085]):
        n = noise(0.035); e = np.exp(-tt(0.035) / 0.007)
        s = bp(n, 3500 + k * 900, 9000) * e
        ring = np.sin(2 * np.pi * (5200 - k * 400) * tt(0.12)) * np.exp(-tt(0.12) / 0.03) * 0.25
        i = int(dt * SR); out[i:i + len(s)] += s; out[i:i + len(ring)] += ring
    return out * 0.55


def breath(d=0.32, lo=1500, hi=6000):
    n = noise(d); x = bp(n, lo, hi); x /= np.max(np.abs(x)) + 1e-9
    return x * np.sin(np.pi * np.linspace(0, 1, len(x))) ** 2 * 0.25


def softtap(f=1800):
    x = bp(noise(0.02), f, f * 2.2) * np.exp(-tt(0.02) / 0.004)
    return x * 0.6


def felt(m=45):
    t = tt(0.5); x = np.zeros(len(t))
    for mm in (m, m + 1):
        f = mf(mm); x += np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t / 0.03)
    x += lp(noise(0.5), 300) * np.exp(-t / 0.02) * 0.8
    return lp(x, 1200) * np.exp(-t / 0.12) * 0.35


def clocktick(f=2400):
    x = bp(noise(0.03), f, f * 1.6) * np.exp(-tt(0.03) / 0.005) + np.sin(2 * np.pi * f * tt(0.03)) * np.exp(-tt(0.03) / 0.006) * 0.4
    return x * 0.5


def tink(f=2600):
    t = tt(0.25)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.05) + 0.5 * np.sin(2 * np.pi * f * 2.41 * t) * np.exp(-t / 0.03)
    x += bp(noise(0.25), 3000, 9000) * np.exp(-t / 0.004) * 0.5
    return x * 0.28


def swish(d=0.4, lo=600, hi=4000):
    n = noise(d); fc = np.geomspace(lo, hi, len(n)); y = np.zeros(len(n)); seg = 1024
    for i in range(0, len(n), seg):
        y[i:i + seg] = bp(n[i:i + seg], fc[i] * 0.7, fc[i] * 1.6, 1)
    y /= np.max(np.abs(y)) + 1e-9
    return lp(y, 7000) * np.sin(np.pi * np.linspace(0, 1, len(y))) ** 1.5 * 0.22


def doorbell(f=1450, amp=1.0):
    t = tt(1.6); x = np.zeros(len(t))
    for r, a, d in [(1, 1, .7), (2.76, .5, .35), (5.4, .3, .18), (8.9, .15, .1)]:
        x += a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * np.exp(-t / d)
    x2 = np.zeros_like(x); j = int(0.11 * SR); x2[j:] = x[:-j] * 0.6
    return (x + x2) * 0.16 * amp


def thunk():
    t = tt(0.3)
    x = np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.05) + lp(noise(0.3), 800) * np.exp(-t / 0.015)
    return x * 0.45


def wind(d):
    x = lp(noise(d), 700); x /= np.max(np.abs(x))
    e = np.sin(np.pi * np.linspace(0, 1, len(x))) ** 1.2 * (1 + 0.3 * np.sin(2 * np.pi * 0.6 * tt(d)))
    return x * e * 0.12


for q in T['hA'][:4]:
    place(snip(), q - 0.02, 0.9, 0.25)
for i, q in enumerate(T['q']):
    place(breath(), q - 0.05, 0.8, -0.45)
for i, ty in enumerate(T['ty']):
    if ty:
        tcur = ty[0] + 0.1
        while tcur < ty[1] - 0.1:
            place(softtap(rng.uniform(1500, 2300)), tcur, 0.35, -0.5); tcur += rng.uniform(0.11, 0.37)
for r in T['rep']:
    if r:
        place(felt(57), r, 0.45, -0.45)
place(clocktick(2600), T['badge'][0], 0.8, -0.4); place(clocktick(2000), T['badge'][0] + 0.33, 0.8, -0.4)
for x in T['xL']:
    place(felt(45), x, 1.0, -0.35)
for c in T['chkR']:
    place(mbox(86, 0.8), c, 1.0, 0.4); place(mbox(93, 0.6), c + 0.07, 1.0, 0.4)
for a, b, f, g in T['sc']:
    place(swish(b - a + 0.1), a, 1.0, 0.35)
for w in [T['tapP'], T['day'], T['time'], T['btn'], T['pintap'], T['time2'], T['btn2'], T['ctap']]:
    place(tink(rng.uniform(2300, 3100)), w, 1.0, 0.35)
place(doorbell(1450), T['toast1'], 1.0, 0.4); place(doorbell(1320), T['toast2'], 0.9, 0.4); place(doorbell(1560, 0.8), T['ctap'] + 0.05, 1.0, 0.0)
place(thunk(), T['pin'] + 0.25, 1.0, 0.4)
place(swish(0.7, 900, 9000) * 0.8, T['route'], 1.0, 0.4)
place(wind(3.2), T['night'], 1.0, 0.0)
place(swish(0.6, 3000, 300), T['exitL'], 1.2, -0.6)
place(swish(0.8, 800, 11000), T['wave'], 1.1, 0.0)
for k, m in enumerate([86, 90, 93, 98, 102]):
    place(mbox(m, 0.7), T['wave'] + 0.25 + k * 0.07 * (1 + 0.15 * k), 0.8, -0.4 + 0.2 * k)
place(swish(0.5, 500, 5000), T['tile'] - 0.15, 0.9, 0.0)
place(tink(3000), T['click2'], 1.1, 0.0); place(doorbell(1700, 0.7), T['click2'] + 0.03, 0.8, 0.0)
place(swish(0.6, 2000, 12000), T['pill'], 0.7, 0.2)

# ------------------------------ mix ------------------------------
def reverb(x, dec=2.2, wet=0.25):
    n = int(dec * SR); t = np.arange(n) / SR
    ir = rng.standard_normal((2, n)) * np.exp(-t / (dec / 6.9))
    ir[:, :int(0.012 * SR)] = 0
    out = np.vstack([signal.fftconvolve(x[c], lp(ir[c], 6000))[:x.shape[1]] for c in range(2)])
    out /= np.max(np.abs(out)) + 1e-9; out *= np.max(np.abs(x)) + 1e-9
    return x + out * wet


M = reverb(M, 2.6, 0.45); S = reverb(S, 1.4, 0.18)
mix = M * 1.0 + S * 0.85
fade = np.ones(N); fe = int((DURATION - 0.25) * SR); fade[fe:] = np.clip(1 - (np.arange(N - fe)) / (0.25 * SR), 0, 1)
mix *= fade
mix = mix[:, :int(DURATION * SR)]
mix /= np.max(np.abs(mix)) + 1e-9; mix *= 0.89
wavfile.write(os.path.join(os.environ.get('OUTDIR', '.'), 'vid_audio.wav'), SR, (mix.T * 32767).astype(np.int16))
print('audio ok')
