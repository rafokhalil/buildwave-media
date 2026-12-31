"""Timeline: "Axtaranda saytın çıxır?" — SEARCH → TAP → THE SITE OPENS for a clothing boutique (ipekbutik.az). Frame 0: a phone
with a search page whose first result is a big live preview of the boutique website; the cursor mascot taps it and the preview
expands into the full site; then live use: price card, size + colour, add to cart (badge), order, WhatsApp question, map;
scroll back to top, 2 notifications, tagline, logo outro. No beat."""
FPS = 30
RENDER_FPS = 60
DURATION = 25.0
T = dict(
    hookA=0.0, hookB=0.12, curIn=0.9, hookOut=2.6,
    keys=[0.12, 0.2, 0.31, 0.38, 0.5, 0.58, 0.67, 0.79, 0.88],
    pk0=1.9, ex0=2.0, ex1=2.65,
    hA=[2.75, 5.45, 8.3, 11.0, 12.8, 14.9, 17.0], hOut=[5.3, 8.15, 10.85, 12.65, 14.75, 16.85, 19.15],
    sc=[[5.5, 6.0, 0, 310], [8.4, 8.9, 310, 650], [14.9, 15.5, 650, 0]],
    pk=3.6, d1=6.45, h1=6.95, btn=7.5, cart=7.95, ord=9.4, toast=9.5, wa=11.6, n1=11.9, pin=13.3, ptap=13.85,
    n2=15.75, n3=16.05,
    twave=17.9, glint=18.2,
    outro0=19.3,
    drop=19.6, t6b=20.0, sweep=20.4, s6_out=21.15,
    streak2=21.2, tile=21.45, wave2_0=21.65, wave2_1=22.15, cur0=21.7, cur1=22.25,
    click2=22.35, wm=22.45, cta1=22.85, cta2=23.15, pill=23.45,
)
