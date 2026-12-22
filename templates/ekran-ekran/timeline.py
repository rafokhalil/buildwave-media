"""Timeline: "Saytın telefonda necə görünür?" — RESPONSIVE MORPH of a guesthouse site (meseevi.az): the site is open in a desktop
browser window from frame 0; the cursor mascot grabs the window edge and drags it → tablet → phone while the sections reflow
(3 room cards in a row → 2 columns → 1 column, links → hamburger). Then the phone version is used: room card + price, date range
+ "Rezerv et", WhatsApp, map pin. Finally the 3 screens side by side ("Hər ekranda eyni sayt."), tagline, logo outro. No beat."""
FPS = 30
RENDER_FPS = 60
DURATION = 25.0
T = dict(
    hookA=0.0, hookB=0.12, sub=0.9, curIn=1.1, hookOut=2.6,
    hA=[2.75, 5.45, 8.3, 11.0, 12.8, 14.9, 16.05, 17.65], hOut=[5.3, 8.15, 10.85, 12.65, 14.75, 15.9, 17.45, 19.15],
    grab=5.1, m1=[5.5, 6.6], m2=[8.4, 9.4], release=9.45,
    sc=[[11.0, 11.55, 0, 330], [12.8, 13.3, 330, 700], [15.95, 16.45, 700, 852], [17.15, 17.6, 852, 0]],
    dcard=3.2, card=11.9, day0=13.5, day2=13.85, btn=14.3, toast=14.4, wa=15.1, msg1=15.3, pin=16.5, pintap=17.0,
    trio=17.55, minA=17.75, minB=17.9, twave=18.1, glint=18.4,
    outro0=19.3,
    drop=19.6, t6b=20.0, sweep=20.4, s6_out=21.15,
    streak2=21.2, tile=21.45, wave2_0=21.65, wave2_1=22.15, cur0=21.7, cur1=22.25,
    click2=22.35, wm=22.45, cta1=22.85, cta2=23.15, pill=23.45,
)
