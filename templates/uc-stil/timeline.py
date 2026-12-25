"""Timeline: "Saytın hansı stildə olsun?" — ONE SITE, THREE STYLES for a pet shop (dordpence.az): the site is open in a phone from frame 0
(Sadə style). Style chips on the left (Sadə / Rəngli / Lüks); the cursor mascot taps them and a lime wave repaints the whole site in each
style; it picks Rəngli, then uses the live site: add 2 products to the cart, order → WhatsApp, map pin. Tagline, logo outro. No beat."""
FPS = 30
RENDER_FPS = 60
DURATION = 25.0
T = dict(
    hookA=0.0, hookB=0.12, curIn=1.1, hookOut=2.6,
    hA=[2.75, 5.45, 8.3, 11.0, 12.8, 14.9, 17.0], hOut=[5.3, 8.15, 10.85, 12.65, 14.75, 16.85, 19.15],
    sw=[[4.2, 1], [6.9, 2], [9.4, 1]], wdur=0.75, pick=10.25, chipsOut=10.7,
    sc=[[12.75, 13.25, 0, 260], [16.4, 16.95, 260, 0]],
    c1=11.7, c2=12.2, btn=13.6, toast=13.7, n1=14.3, pin=15.2, ptap=15.8,
    twave=17.3, glint=17.6,
    outro0=19.3,
    drop=19.6, t6b=20.0, sweep=20.4, s6_out=21.15,
    streak2=21.2, tile=21.45, wave2_0=21.65, wave2_1=22.15, cur0=21.7, cur1=22.25,
    click2=22.35, wm=22.45, cta1=22.85, cta2=23.15, pill=23.45,
)
