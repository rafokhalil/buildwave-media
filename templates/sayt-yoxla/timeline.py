"""Timeline: "Yaxşı saytda nə olmalıdır?" — a CHECKLIST ticked on a LIVE car-service site (ustaavto.az): the phone shows the site from frame 0 with only header+hero real and grey skeleton blocks below; a 5-item checklist on the left (Logo və ad / Xidmət, qiymət / Onlayn növbə / WhatsApp / Xəritə). The cursor mascot ticks each item → a lime wave line sweeps the matching skeleton away and the real section appears, then the mascot uses it (service row, day+time booking, WhatsApp message, map pin). Tagline "Belə saytı biz quraq."; logo outro. Free-flowing music (no beat)."""
FPS = 30
RENDER_FPS = 60
DURATION = 24.0
T = dict(
    hookA=0.0, hookB=0.12, sub=0.9, curIn=1.1, hookOut=2.6,
    hA=[2.75, 4.75, 8.0, 11.5, 13.75, 16.1], hOut=[4.6, 7.85, 11.35, 13.6, 15.95, 17.35],
    tick=[3.2, 5.0, 8.5, 11.7, 14.1],
    rev=[[5.1, 5.9], [8.6, 9.3], [11.8, 12.2], [14.2, 14.8]],
    sc=[[7.75, 8.3, 0, 400], [13.4, 13.95, 400, 754], [16.15, 16.9, 754, 0]],
    svc=6.6, day=9.6, time=10.1, btn=10.6, toast=10.7, wa=12.6, msg1=12.8, pin=14.9, pintap=15.4, allok=16.2,
    outro0=17.45,
    drop=18.0, t6b=18.5, sweep=18.9, s6_out=19.65,
    streak2=19.70, tile=20.00, wave2_0=20.20, wave2_1=20.70, cur0=20.25, cur1=20.80,
    click2=20.90, wm=21.00, cta1=21.40, cta2=21.70, pill=22.00,
)
