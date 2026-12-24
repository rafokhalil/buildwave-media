"""Timeline: "Tort sexinə sayt lazımdır?" — DRAG-AND-DROP SITE BUILDER for a cake shop (sirindilim.az): the site is open in a phone
from frame 0 (header + hero real, four dashed empty slots below). Block chips pop up on the left (Tortlar / Sifariş / Əlaqə / Xəritə);
the cursor mascot grabs each and drops it into its slot, where it unfolds into the real section. "Yayımla" → lime wave publishes it,
then the live site is used: pick a cake, pick 31 dek, order → WhatsApp order notifications. Tagline, logo outro. No beat."""
FPS = 30
RENDER_FPS = 60
DURATION = 25.0
T = dict(
    hookA=0.0, hookB=0.12, curIn=1.1, hookOut=2.6,
    hA=[2.75, 5.45, 8.3, 11.0, 12.8, 14.9, 17.0], hOut=[5.3, 8.15, 10.85, 12.65, 14.75, 16.85, 19.15],
    # blocks: chip pop, grab (cursor arrives), drop
    blk=[[2.8, 3.5, 4.3], [5.6, 6.2, 7.0], [8.7, 9.3, 10.0], [11.1, 11.6, 12.2]],
    sc=[[8.35, 8.85, 0, 260], [11.0, 11.4, 260, 470], [13.4, 14.1, 470, 0], [15.5, 16.0, 0, 330]],
    pub=13.0, wave0=13.1, wave1=13.8,
    card=15.2, day=16.1, btn=16.5, toast=16.6, n1=17.3, n2=17.9, twave=18.0, glint=18.3,
    outro0=19.3,
    drop=19.6, t6b=20.0, sweep=20.4, s6_out=21.15,
    streak2=21.2, tile=21.45, wave2_0=21.65, wave2_1=22.15, cur0=21.7, cur1=22.25,
    click2=22.35, wm=22.45, cta1=22.85, cta2=23.15, pill=23.45,
)
