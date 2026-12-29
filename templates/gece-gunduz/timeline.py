"""Timeline: "Sayt gecə-gündüz işləsin?" — A DAY IN THE LIFE OF A WEBSITE for a dental clinic (gulusdent.az). The finished site is
in a phone on the right from frame 0; on the left a live clock panel (time rolls 09:00 → 12:30 → 17:45 → 20:10 → 02:15 → 08:55,
sun/moon, day/night tint) and an activity log "Bu gün · gulusdent.az" that fills as visitors (the cursor mascot) use the site:
price card, online booking, WhatsApp question, map, a night booking while the clinic is closed. Morning: panels slide away,
phone to centre, "2 yeni növbə" notifications. Tagline, logo outro. No beat."""
FPS = 30
RENDER_FPS = 60
DURATION = 25.0
T = dict(
    hookA=0.0, hookB=0.12, curIn=1.0, hookOut=2.6,
    hA=[2.75, 5.45, 8.3, 11.0, 12.8, 14.9, 17.0], hOut=[5.3, 8.15, 10.85, 12.65, 14.75, 16.85, 19.15],
    # clock keyframes (t, minutes since 00:00 of day 1)
    clk=[[0, 540], [2.75, 540], [3.15, 554], [5.45, 554], [5.95, 750], [8.3, 750], [8.8, 1065], [11.0, 1065], [11.4, 1210],
         [12.7, 1210], [13.25, 1575], [15.1, 1575], [15.7, 1975]],
    log=[3.75, 7.6, 9.45, 11.95, 14.4],
    sc=[[5.5, 6.05, 0, 260]],
    pk=3.6, d1=6.45, h1=6.95, btn=7.5, wa=9.05, n1=9.35, pin=11.4, ptap=11.9,
    night0=12.7, night1=13.25, reset=12.9, d2=13.45, h2=13.9, btn2=14.35, toast=14.45, day0=15.15, day1=15.7,
    mv0=15.2, mv1=15.85, n2=17.15, n3=17.45,
    twave=17.9, glint=18.2,
    outro0=19.3,
    drop=19.6, t6b=20.0, sweep=20.4, s6_out=21.15,
    streak2=21.2, tile=21.45, wave2_0=21.65, wave2_1=22.15, cur0=21.7, cur1=22.25,
    click2=22.35, wm=22.45, cta1=22.85, cta2=23.15, pill=23.45,
)
