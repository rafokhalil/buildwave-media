"""Timeline: "Yalnız səhifə, yoxsa sayt?" — SIDE-BY-SIDE COMPARISON for a barbershop (ustadbarber.az): left phone = a social
profile page only (DM-based: "Qiymət üçün direct-ə yazın"), right phone = the real website, both from frame 0. Four customer
questions (price / booking / address / 1 a.m.): on the left the DM waits, gets a vague reply or no reply (red chips); on the right
the cursor mascot answers each on the site (price row, day+time+Növbə al, map pin + route, night booking) (lime chips).
Then the page phone leaves, the site moves to centre with feature pills + lime wave; tagline "Səhifə qalsın, sayt da olsun."; logo outro. No beat."""
FPS = 30
RENDER_FPS = 60
DURATION = 24.0
T = dict(
    curIn=0.9, hookOut=2.55,
    hA=[2.7, 6.6, 10.4, 13.8, 17.2], hOut=[6.4, 10.2, 13.6, 16.9, 20.3],
    sc=[[3.0, 3.5, 0, 330], [6.9, 7.4, 330, 600], [17.1, 17.8, 600, 0]],
    q=[2.95, 6.85, 10.65, 14.05], ty=[[3.35, 4.85], [7.2, 8.4], [11.0, 12.0], None], rep=[4.9, 8.4, 12.0, None],
    badge=[4.55, 8.9, None, 14.6], xL=[5.4, 9.4, 12.9, 15.9],
    tapP=3.9, day=7.7, time=8.1, btn=8.5, toast1=8.6, pin=11.0, pintap=11.6, route=12.05, night=13.8, time2=14.5, btn2=14.9, toast2=15.0,
    chkR=[4.3, 8.9, 12.3, 15.3],
    exitL=17.0, move=[17.0, 17.7], wave=17.8, feats=[18.0, 18.15, 18.3, 18.45], glint=18.5, ctap=19.15, fo=20.25,
    streak2=20.6, tile=20.85, wave2_0=21.05, wave2_1=21.55, cur0=21.1, cur1=21.65, click2=21.75, wm=21.85, cta1=22.25, cta2=22.55, pill=22.85,
)
