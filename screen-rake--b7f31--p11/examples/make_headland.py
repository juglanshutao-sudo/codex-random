"""Original grayscale plate Northern Light. No external image or font files."""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
rng = random.Random(419)
W, H = 960, 720
y, x = np.mgrid[:H, :W]
r = np.hypot((x-274)/175, (y-205)/166)
sky = 214 + 31*np.exp(-r*.9) - 32*(1-y/H) + 7*np.cos((y+x*.06)/35)
sea = 164 - .18*(y-435) + 16*np.sin(x/103) + 10*np.cos(y/28)
light = np.exp(-((x-274-18*np.sin(y/60))/(52+.35*(y-430).clip(0)))**2)
sea += 64*light
field = np.where(y < 434, sky, sea).clip(0,255).astype('uint8')
im = Image.fromarray(field)
d = ImageDraw.Draw(im)
d.ellipse((221,151,327,257),fill=255)
# High, thin cloud fillets and birds interrupt the long diagonal screen.
for cx,cy,length in [(106,120,150),(432,157,91),(54,310,142),(362,286,112),(710,99,85)]:
    d.polygon([(cx,cy),(cx+length*.42,cy-6),(cx+length,cy-2),
               (cx+length*.35,cy+4),(cx+15,cy+4)],fill=227)
for bx,by,s in [(380,246,1),(423,231,.75),(461,240,.54)]:
    d.line([(bx-13*s,by-3*s),(bx-5*s,by-4*s),(bx,by),
            (bx+6*s,by-7*s),(bx+14*s,by-8*s)],fill=73,width=3)
d.polygon([(0,421),(70,402),(112,409),(174,386),(239,407),(294,423),
           (343,427),(392,436),(0,437)],fill=157)
d.polygon([(0,434),(0,421),(80,415),(154,428),(231,426),(321,436)],fill=105)
# Short elongated wave facets grow towards the foreground.
for i in range(1030):
    h = rng.randint(437,719)
    k = (h-430)/290
    px = rng.randint(-24,955)
    wid = (3 + 32*k)*rng.uniform(.4,1.9)
    shade = int(np.clip(int(field[h,min(max(px,0),959)])+rng.choice([-50,-37,42,70]),22,251))
    d.polygon([(px,h),(px+wid*.68,h-1-k*2),(px+wid,h),
               (px+wid*.3,h+k*2.6)],fill=shade)
# Headland and geological facets.
ridge=[(266,632),(330,591),(376,575),(421,542),(492,524),(548,498),
       (574,469),(641,465),(658,452),(725,455),(779,432),(823,440),
       (877,405),(921,412),(960,396)]
d.polygon(ridge+[(960,720),(357,720),(252,681),(203,657)],fill=48)
d.polygon(ridge+[(960,436),(899,451),(853,449),(784,480),(728,480),(676,500),
                  (606,493),(583,515),(511,538),(429,559),(371,596)],fill=143)
facets=[
    ([(252,652),(330,599),(292,648),(275,684),(205,658)],110),
    ([(282,657),(369,594),(328,657),(307,696),(273,686)],82),
    ([(347,648),(425,562),(499,536),(450,577),(389,642),(364,696),(324,684)],104),
    ([(429,607),(490,543),(542,529),(507,580),(469,604),(435,682),(412,689)],76),
    ([(499,623),(570,520),(588,519),(574,560),(532,618),(508,703),(473,706)],121),
    ([(549,619),(610,503),(676,503),(635,532),(612,596),(551,720),(515,720)],70),
    ([(652,575),(703,495),(746,485),(720,531),(698,552),(680,633),(639,681)],93),
    ([(747,583),(796,476),(853,457),(835,506),(796,556),(775,643),(742,707)],111),
    ([(843,624),(895,461),(958,439),(930,493),(897,545),(884,590)],73)]
for points, shade in facets:
    d.polygon(points,fill=shade)
# Keeper's house and an octagonal lighthouse with tapered masonry faces.
d.polygon([(650,418),(713,417),(713,455),(650,456)],fill=213)
d.polygon([(713,417),(729,405),(729,450),(713,455)],fill=116)
d.polygon([(638,420),(662,395),(722,393),(712,419)],fill=62)
d.polygon([(712,419),(722,393),(738,408),(726,412)],fill=87)
d.rectangle((660,426,669,440),fill=62)
d.rectangle((682,425,690,440),fill=73)
d.polygon([(594,470),(610,303),(639,303),(658,466),(637,476)],fill=231)
d.polygon([(629,305),(639,303),(658,466),(641,473)],fill=124)
d.polygon([(605,352),(644,349),(647,373),(602,378)],fill=63)
d.polygon([(634,350),(644,349),(647,373),(637,374)],fill=36)
d.rectangle((616,321,622,333),fill=58)
d.polygon([(618,450),(620,429),(626,427),(630,430),(631,450)],fill=65)
d.polygon([(604,304),(642,303),(648,296),(600,296)],fill=66)
d.rectangle((604,267,641,292),fill=177)
d.rectangle((610,270,617,288),fill=222)
d.rectangle((622,269,630,287),fill=249)
d.line([(605,290),(605,267),(640,267),(640,290)],fill=53,width=4)
d.line([(620,267),(620,289)],fill=80,width=3)
d.polygon([(598,267),(622,247),(646,266),(643,269)],fill=42)
d.line([(622,247),(622,238)],fill=58,width=3)
d.line([(596,284),(650,284)],fill=73,width=2)
for sx in [596,606,636,649]:
    d.line([(sx,284),(sx,296)],fill=72,width=2)
d.line([(595,296),(651,296)],fill=45,width=4)
# Low foreground shelf and boulders emphasize the bright surf.
d.polygon([(0,682),(31,670),(62,678),(102,674),(147,692),(187,687),
           (217,704),(257,711),(272,720),(0,720)],fill=47)
for sx,sy,size in [(179,632,18),(141,620,13),(88,591,9),(35,568,13),(162,654,25)]:
    d.polygon([(sx-size,sy),(sx,sy-size*.4),(sx+size*.6,sy-size*.28),
               (sx+size,sy),(sx+1,sy+2)],fill=68)
im.save(OUT/'headland.png')
