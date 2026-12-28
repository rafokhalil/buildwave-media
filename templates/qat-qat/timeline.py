"""Timeline: "Mebel salonuna sayt quraq?" — LAYERS PANEL → LIVE SITE for a furniture shop (qozmebel.az). A design-tool layers panel
("Qatlar") + a brand style panel on the left, the site in a phone on the right from frame 0 (header + hero on, 4 dashed empty slots).
The cursor mascot flips each layer's switch ON; a lime spark flies into the phone and that section builds: Kataloq, Rəng seçimi,
Çatdırılma/Sifariş, WhatsApp+Xəritə. Then the panels slide away, the phone comes to the centre and the mascot uses the site
(sofa colour swatches recolour the sofa, Divan card, Sabah, Sifariş et → WhatsApp), map pin. Tagline, logo outro. No beat."""
FPS = 30
RENDER_FPS = 60
DURATION = 25.0
ENTER = [4.05, 6.8, 9.45, 11.75]
T = dict(
    hookA=0.0, hookB=0.12, curIn=1.0, hookOut=2.6,
    hA=[2.75, 5.45, 8.3, 11.0, 12.8, 14.9, 17.0], hOut=[5.3, 8.15, 10.85, 12.65, 14.75, 16.85, 19.15],
    lst=[e - 0.9 for e in ENTER], keys=[[], [], [], []], enter=ENTER, fly=0.32, build=0.7,
    sc=[[8.3, 8.8, 0, 200], [10.9, 11.4, 200, 450]],
    mv0=12.6, mv1=13.25,
    gal=13.35, galOut=14.0, pk=14.45, day=15.75, btn=16.2, toast=16.3, n1=16.75, pin=17.25, ptap=17.75,
    twave=17.6, glint=17.9,
    outro0=19.3,
    drop=19.6, t6b=20.0, sweep=20.4, s6_out=21.15,
    streak2=21.2, tile=21.45, wave2_0=21.65, wave2_1=22.15, cur0=21.7, cur1=22.25,
    click2=22.35, wm=22.45, cta1=22.85, cta2=23.15, pill=23.45,
)
