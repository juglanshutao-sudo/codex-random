"""Original two-colour linocut-inspired river panorama. Run with Pillow to redraw."""
import random
from pathlib import Path
from PIL import Image, ImageDraw
R=random.Random(1884)
im=Image.new("RGB",(710,200),"#efcb88")
d=ImageDraw.Draw(im)
navy="#203c42"; mid="#698480"; pale="#e8bc7a"; water="#99aaa0"; foam="#e9cf9b"; orange="#ca6141"
def poly(pts,c):d.polygon(pts,fill=c)
def line(pts,c,w=1):d.line(pts,fill=c,width=w)
d.ellipse((446,17,526,97),fill="#db7949")
for x,y in [(105,43),(350,22),(365,27),(580,43),(291,40)]:
    line([(x-6,y-2),(x-2,y-1),(x,y+1),(x+3,y-2),(x+7,y-4)],navy,1)
poly([(0,109),(53,101),(85,100),(147,95),(218,98),(241,95),(322,96),(356,94),(402,97),(500,95),(550,98),(635,91),(709,86),(709,126),(0,126)],"#b0ac89")
for x in range(530,710,3):
    y=104-(x-530)*.095; h=R.randint(3,14)
    poly([(x-4,y),(x,y-h),(x+3,y)],mid)
poly([(0,114),(53,105),(92,100),(139,102),(207,110),(228,112),(212,118),(0,123)],mid)
for x in range(9,177,5):
    y=108-8*max(0,1-abs((x-90)/82));h=R.randint(4,17)
    poly([(x-3,y),(x,y-h),(x+3,y)],mid)
poly([(0,122),(151,117),(224,118),(291,114),(356,115),(430,110),(498,113),(604,110),(710,105),(710,200),(0,200)],water)
for j in range(820):
    y=R.randint(112,199);x=R.randint(-10,710)
    line([(x,y),(x+R.randint(2,25),y)],R.choice([foam,foam,mid,water]),1)
# Lower hull, paddle box, wheel-house, funnels, tie wires and whistle.
poly([(215,133),(238,133),(264,129),(425,129),(461,124),(445,139),(428,145),(255,145),(229,140)],navy)
poly([(241,125),(419,125),(419,130),(243,130)],foam)
d.rectangle((255,109,402,123),fill=navy)
d.rectangle((257,110,399,120),fill=foam)
for x in range(261,397,12): d.rectangle((x,111,x+6,118),fill=navy)
d.rectangle((251,105,408,108),fill=navy)
poly([(253,103),(398,103),(409,106),(249,106)],orange)
d.rectangle((274,94,369,102),fill=foam)
for x in range(277,367,10): d.rectangle((x,95,x+5,100),fill=navy)
d.rectangle((269,91,376,94),fill=navy)
d.rectangle((351,83,367,91),fill=foam)
d.rectangle((353,84,358,89),fill=navy)
d.rectangle((360,84,365,89),fill=navy)
line([(348,82),(370,82)],navy,2)
poly([(292,91),(289,68),(295,68),(301,91)],navy)
poly([(291,77),(290,72),(296,72),(297,77)],orange)
d.rectangle((287,66,296,69),fill=navy)
poly([(313,91),(310,63),(316,63),(322,91)],navy)
poly([(311,73),(311,68),(317,68),(318,73)],orange)
d.rectangle((308,61,317,64),fill=navy)
for x,y,s in [(308,56,3),(303,53,4),(297,53,5),(291,49,6),(282,48,6),(274,49,5),(268,47,4),(262,48,3),(254,45,2)]:
    d.ellipse((x-s,y-s,x+s*1.4,y+s*.9),fill=mid)
for a,b in [((266,105),(259,72)),((259,72),(230,129)),((259,76),(279,99)),((392,105),(383,72)),((383,73),(438,130)),((383,75),(370,91))]:line([a,b],navy)
poly([(383,72),(395,74),(385,77)],orange)
d.pieslice((311,109,351,146),180,360,fill=orange,outline=navy,width=2)
for x,y in [(315,124),(318,118),(324,114),(331,113),(338,115),(344,119),(347,125)]:line([(331,128),(x,y)],navy)
for x in range(234,441,8):line([(x,126),(x,122)],navy)
line([(232,122),(439,122)],navy)
for x in range(245,437,12):d.ellipse((x,135,x+2,137),fill=foam)
for j in range(40):
    x=R.randint(207,463);y=R.randint(146,158)
    line([(x,y),(x+R.randint(3,20),y)],mid)
# Foreground navigation beacon and reeds.
poly([(609,129),(617,85),(622,85),(630,129)],foam)
poly([(614,99),(623,99),(625,107),(613,107)],orange)
d.rectangle((616,79,622,85),fill=navy)
poly([(613,79),(619,73),(625,79)],navy)
poly([(598,130),(608,126),(629,126),(638,131)],navy)
poly([(561,200),(598,190),(627,184),(659,178),(710,171),(710,200)],navy)
for j in range(125):
    x=R.randint(620,709);y=201-(x-561)*.19
    line([(x,y),(x+R.randint(-6,4),y-R.randint(3,18))],navy)
im.save(Path(__file__).with_name("harbor.png"),optimize=True)
