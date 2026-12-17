"""Timeline: "Saytın hələ də belədir?" — BEFORE → AFTER redesign of a florist site (gulbagi.az): the phone shows an old 2009-style site from frame 0, red problem callouts (Şəkil / Qiymət / Düymə yoxdur), the cursor mascot drags a lime wave handle down the screen and wipes the old site into the new one, then scrolls through features (catalogue+prices, delivery slots, order → WhatsApp, map pin), final before/after split compare. Tagline "Saytını biz təzələyək."; logo outro. Free-flowing music (no beat)."""
FPS = 30
RENDER_FPS = 60
DURATION = 24.0
T = dict(
    hookA=0.0, hookB=0.12, sub=0.9, curIn=1.1, hookOut=2.6,
    hA=[2.75, 4.75, 6.45, 8.35, 10.05, 12.45, 15.0], hOut=[4.6, 6.3, 8.2, 9.9, 12.3, 14.85, 17.35],
    prob=[3.0, 3.55, 4.1],
    wipe0=5.0, wipe1=6.2,
    sc=[[6.45, 6.95, 0, 400], [8.35, 8.8, 400, 700], [12.45, 12.9, 700, 840], [14.85, 15.25, 840, 0]],
    heart=7.45, chip=9.2, btn=10.5, toast=10.65, wa=11.4, msg1=11.55, pin=12.95, pintap=13.6,
    cmp0=15.5, cmp1=16.2, cmp2=16.5, cmp3=17.2,
    outro0=17.45,
    drop=18.0, t6b=18.5, sweep=18.9, s6_out=19.65,
    streak2=19.70, tile=20.00, wave2_0=20.20, wave2_1=20.70, cur0=20.25, cur1=20.80,
    click2=20.90, wm=21.00, cta1=21.40, cta2=21.70, pill=22.00,
)
