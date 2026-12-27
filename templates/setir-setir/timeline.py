"""Timeline: "Fotostudiyaya sayt yazırıq." — LIVE CODE → LIVE SITE for a photo studio (anifoto.az). A code editor + keyboard on the left,
the site in a phone on the right from frame 0 (header + hero built, 4 dashed placeholders). Each typed code line (Enter) shoots a lime
spark into the phone and that section builds: Paketlər, Qalereya, Rezerv, WhatsApp+Xəritə. Then the editor slides away, the phone comes to
the centre and the cursor mascot uses the live site (gallery lightbox, package, day, Rezerv et → WhatsApp), map pin. Tagline, logo outro. No beat."""
import random
FPS = 30
RENDER_FPS = 60
DURATION = 25.0
LINES = [  # (typing start, text) -> Enter right after the last char
    (2.95, '  <paketlər qiymət="₼"/>'),
    (5.75, '  <qalereya say="6"/>'),
    (8.55, '  <rezerv gün saat/>'),
    (10.85, '  <whatsapp/> <xəritə/>'),
]
_r = random.Random(1227)
KEYS = []; ENTER = []
for st, tx in LINES:
    t = st; ks = []
    for i, ch in enumerate(tx):
        if i < 2: continue  # indentation is auto
        t += _r.uniform(0.03, 0.062) + (0.045 if ch in ' =/' else 0)
        ks.append(round(t, 3))
    KEYS.append(ks); ENTER.append(round(t + 0.16, 3))
T = dict(
    hookA=0.0, hookB=0.12, curIn=1.0, hookOut=2.6,
    hA=[2.75, 5.45, 8.3, 11.0, 12.8, 14.9, 17.0], hOut=[5.3, 8.15, 10.85, 12.65, 14.75, 16.85, 19.15],
    lines=[tx for _, tx in LINES], lst=[st for st, _ in LINES], keys=KEYS, enter=ENTER, fly=0.32, build=0.7,
    sc=[[8.3, 8.8, 0, 200], [10.9, 11.4, 200, 450]],
    mv0=12.6, mv1=13.25,
    gal=13.35, galOut=14.15, pk=14.45, day=15.75, btn=16.2, toast=16.3, n1=16.75, pin=17.25, ptap=17.75,
    twave=17.6, glint=17.9,
    outro0=19.3,
    drop=19.6, t6b=20.0, sweep=20.4, s6_out=21.15,
    streak2=21.2, tile=21.45, wave2_0=21.65, wave2_1=22.15, cur0=21.7, cur1=22.25,
    click2=22.35, wm=22.45, cta1=22.85, cta2=23.15, pill=23.45,
)
if __name__ == '__main__':
    print(T['enter'], [k[-1] for k in KEYS])
