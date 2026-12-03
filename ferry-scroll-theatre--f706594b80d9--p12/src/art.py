"""Draw the original continuous relief-print river and its separate silhouette."""
from pathlib import Path
from random import Random
from math import sin, cos
from geometry import HEIGHT, LENGTH, MASK, STEP

ROOT = Path(__file__).resolve().parents[1]
R = Random(1817)
ink, rust, ivory = "#182e30", "#a4442c", "#f2dbad"
parts = []
def raw(s):
    parts.append(s)
def path(d, fill, stroke="none", sw=1, extra=""):
    raw(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')
def line(d, color, w=1, extra=""):
    path(d, "none", color, w, extra)
def rect(x,y,w,h,color,extra=""):
    raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" {extra}/>')
def circle(x,y,r,color):
    raw(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')
def group(x,y=0,s=1):
    raw(f'<g transform="translate({x} {y}) scale({s})">')
def end():
    raw('</g>')
def ridge(x,i):
    return (99+24*i + (23-3*i)*sin(x/(73+17*i)+i*.81) +
            (15-i*2)*sin(x/(37+9*i)+i*2.19) + 4*sin(x/7.8+i))
def bird(x,y,s):
    group(x,y,s)
    path("M-16 -4Q-9 -7 -1 1Q4 -5 12 -4Q5 -2 0 4Q-7 0 -16 -4Z",ink)
    end()
def pine(x,y,s,mirror=1):
    raw(f'<g transform="translate({x} {y}) scale({s*mirror} {s})">')
    path("M-53 5Q-24 -6 -15 -39Q-9 -64 -30 -84Q-40 -96 -40 -110Q-33 -92 -14 -83Q3 -77 5 -65Q8 -84 19 -93Q36 -104 54 -102L55 -100Q31 -98 23 -85Q9 -71 15 -58Q24 -66 40 -72Q57 -74 71 -89L76 -91Q69 -72 50 -65Q25 -57 19 -42Q8 -24 13 -9L29 -3L39 2Z",ink)
    for i in range(7):
        line(f"M{-21+i*4} -3Q{-7+i*2} -19 {1+i} -40", "#b29e72",.8)
    clusters=[(-41,-105,23),(-60,-110,27),(-21,-119,27),(0,-109,19),(30,-99,22),(55,-111,33),(78,-97,25),(83,-81,22),(103,-88,19),(-50,-87,24)]
    for xx,yy,r in clusters:
        points=[(xx-r,yy+6)]
        for k in range(31):
            u=k/30
            points.append((xx-r+2*r*u, yy+3 - 11*sin(3.14159*u) - R.uniform(-1,5)))
        points.extend([(xx+r-8,yy+6),(xx+r-18,yy+7),(xx-3,yy+5),(xx-14,yy+8)])
        path("M"+" ".join(f"{a:.1f},{b:.1f}" for a,b in points)+"Z",ink)
        for k in range(14):
            u=R.uniform(-.87,.87)
            xx1=xx+u*r
            yy1=yy+R.uniform(-3,3)-3*(1-abs(u))
            line(f"M{xx1:.1f} {yy1:.1f}l3 -2", "#8c9b87",.7)
    end()
def hut(x,y,s,lit=False):
    group(x,y,s)
    path("M-31 0V-27H25V0Z","#c3a479")
    path("M-32 -28L-19 -45H11Q22 -31 36 -29L32 -26H-39Z",ink)
    path("M-19 -41H11L22 -32H-27Z","#626f61")
    for k in range(-21,17,5):
        line(f"M{k} -38l-5 6",ivory,.7)
    rect(-22,-22,10,11, "#eab667" if lit else "#52645c")
    rect(5,-23,10,23,ink)
    line("M-29 -2H23M-28 -6H-4M-23 -16H-11M-17 -23v11", "#514d41",1)
    end()
def person(x,y,s,coat,pose=False):
    group(x,y,s)
    path("M-5 -35Q-2 -43 4 -39Q10 -37 5 -29L3 -27L8 -20L11 -5L7 -4L7 4L3 4L0 -7L-3 4L-7 4L-5 -10L-9 -10L-6 -25L-2 -29Z",ink)
    path("M-5 -27Q0 -30 5 -25L6 -17L10 -5L-9 -7Z",coat)
    path("M-10 -36Q-4 -38 -2 -42Q1 -44 6 -39L12 -37L9 -35Z",ink)
    if pose:
        path("M3 -24Q8 -24 12 -19L24 -24L25 -21L11 -15L2 -19Z",coat)
    else:
        line("M3 -23L11 -17L18 -22",ink,3)
    end()
def boat(x,y,s,variant):
    group(x,y,s)
    path("M-105 -13Q-91 -3 -72 -2L63 -2Q84 -4 103 -16Q98 -4 78 7Q24 14 -68 11Q-93 4 -105 -13Z",ink)
    path("M-91 -4Q-31 3 53 0Q79 0 96 -9Q77 4 59 6Q-51 12 -84 2Z","#aa6c45")
    line("M-85 0Q-40 9 38 6M-76 3Q-26 11 19 8",ivory,.9)
    if variant=="cover":
        line("M-47 -1v-50M24 -1v-50",ink,2)
        person(-2,-3,.78,rust)
    else:
        person(-50,-4,.9, "#ce8851",True)
        person(14,-3,.62,rust,True)
        line("M-85 23L-9 -65",ink,2)
    if variant=="lamp":
        line("M58 -3v-45h13v8",ink,2.5)
        path("M63 -36l8 -5l8 6l-3 2H63Z",ink)
        path("M64 -32h13l-2 17h-9Z","#ffcf74")
        line("M64 -32h13l-2 17h-9Z M71 -30v14",ink,1.6)
    end()
def reed(x,y,s):
    group(x,y,s)
    for k in range(22):
        xx=R.uniform(-20,20)
        high=R.uniform(8,37)
        drift=R.uniform(-16,16)
        path(f"M{xx:.1f} 0q{drift*.5:.1f} {-high*.62:.1f} {drift:.1f} {-high:.1f}q{-drift*.55:.1f} {high*.77:.1f} {-drift+1.8:.1f} {high:.1f}Z",ink)
    end()
def pier(x,y,s):
    group(x,y,s)
    for p in [-76,-27,30,68]:
        rect(p,-1,5,24,ink)
        line(f"M{p} 18l40 -18",ink,1)
    path("M-85 -3L80 -5L76 0L-82 2Z",ink)
    for k in range(-70,77,12):
        line(f"M{k} -3l4 -2","#cba678",.8)
    end()

raw(f'<svg xmlns="http://www.w3.org/2000/svg" width="{LENGTH}" height="{HEIGHT}" preserveAspectRatio="none" viewBox="0 0 {LENGTH} {HEIGHT}">')
raw('''<defs>
<linearGradient id="sky"><stop stop-color="#f1d6a8"/><stop offset=".25" stop-color="#e5bd87"/><stop offset=".49" stop-color="#aeb6a4"/><stop offset=".68" stop-color="#9aa5a0"/><stop offset=".82" stop-color="#889899"/><stop offset="1" stop-color="#677d82"/></linearGradient>
<linearGradient id="water"><stop stop-color="#a1ada0"/><stop offset=".24" stop-color="#aab1a0"/><stop offset=".47" stop-color="#859e9a"/><stop offset=".73" stop-color="#779391"/><stop offset="1" stop-color="#577a7c"/></linearGradient>
<pattern id="fiber" width="187" height="113" patternUnits="userSpaceOnUse">''')
for i in range(600):
    x,y=R.uniform(0,187),R.uniform(0,113)
    raw(f'<path d="M{x:.1f} {y:.1f}l{R.uniform(.3,2.2):.1f} -.15" stroke="{ink if i%2 else ivory}" stroke-opacity=".24" stroke-width=".5"/>')
raw('</pattern></defs>')
rect(0,0,LENGTH,HEIGHT,"url(#sky)")
# Striated sun and its passage into a pinprick moon.
for x,y,r,c in [(568,61,38,"#c06545"),(2328,47,14,"#ede0ac"),(3598,55,18,"#e9d4a3")]:
    circle(x,y,r,c)
    for k in range(10):
        dy=R.uniform(-r*.8,r*.83)
        line(f"M{x-r*.82:.1f} {y+dy:.1f}h{R.uniform(3,r):.1f}", "#edc194",.6)
for x in range(14,LENGTH,19):
    xx=x+R.uniform(-17,17)
    yy=R.uniform(10,110)
    length=R.uniform(9,73)
    line(f"M{xx:.1f} {yy:.1f}q{length*.7:.1f} .6 {length:.1f} -.2","#f1d6ac",R.uniform(.35,1.05))
for i,col in enumerate(("#b0aaa0","#8a9a92","#647f79")):
    xs=list(range(-12,LENGTH+22,6))
    values=[(x,ridge(x,i)) for x in xs]
    d="M"+" ".join(f"{x},{y:.1f}" for x,y in values)+f" L{LENGTH+20},201H-12Z"
    path(d,col)
    for x in range(3,LENGTH,5+i):
        y=ridge(x,i)+R.uniform(2,9)
        if sin(x/44+i)>.0:
            dy=R.uniform(3,17)
            line(f"M{x} {y:.1f}l{-dy*.58:.1f} {dy:.1f}", "#d2c9ac" if i==0 else "#b7bcaa",.85)
rect(0,179,LENGTH,121,"url(#water)")
for k in range(1450):
    x=R.uniform(-15,LENGTH); y=R.uniform(179,301)
    w=R.uniform(4,30)*(1+(y-179)/96)
    line(f"M{x:.1f} {y:.1f}q{w*.35:.1f} {-R.uniform(.15,2):.1f} {w:.1f} 0", R.choice(("#425e59","#d7caa6","#d4d0b2","#688880")),R.uniform(.55,1.4))
# The far bank, punctuated by individual villages and landing steps.
for x in (130,720,1500,2180,2720,3180,3730):
    group(x,180)
    path("M-160 -1Q-112 -7 -72 -6Q-57 -13 -36 -10Q10 -24 40 -14Q80 -15 113 -5L158 0Q60 4 -51 2Z","#516c62")
    for off,sc in ((-68,.34),(-33,.46),(8,.54),(52,.33)):
        hut(off,-9,sc,x>3000)
    end()
for x,y,s in [(379,52,.52),(407,44,.37),(434,55,.41),(1030,34,.5),(1062,28,.36),(2910,60,.6),(2964,48,.43)]:
    bird(x,y,s)
# I. Daylight departure. The shade serves as the roof of a small quay shelter.
group(0)
path("M0 189Q47 163 93 180L143 193L194 196L228 201L285 203L281 208L204 211H157L137 216H66L43 220H0Z","#3f625a")
pine(5,189,1.45)
pine(85,186,.7)
hut(121,187,.76)
pier(253,203,.87)
boat(329,229,.83,"open")
rect(429,174,2.7,26,ink); rect(495,169,3,29,ink)
pier(465,198,.52)
path("M0 260Q54 251 80 254L126 262L138 259L173 265L230 270Q178 277 148 278Q86 272 0 292Z",ink)
reed(34,264,1.15); reed(99,261,.65)
end()
# II. The capital is in the stationary plane; the river brings the pier under it.
group(STEP)
path("M42 177Q101 144 156 146Q204 145 252 150L279 163L306 167L304 177H42Z","#43655d")
pine(153,148,.57)
path("M233 146L270 137L274 165L288 177L229 177Z","#51695c")
path("M650 118L683 117L698 145L734 165L767 175L767 181L662 178L660 144Z","#536a60")
for off in range(4):
    line(f"M666 {135+off*8}l{12+off*4} 4","#9aa48d",1)
path("M443 131L479 129L481 163L455 166L441 162Z",ink)
path("M231 145Q337 117 455 118Q558 111 680 118L706 133Q598 131 536 142Q496 149 492 165L480 166Q456 137 423 154L402 168L387 167Q375 141 338 144Q316 145 296 165L286 168Q278 153 267 156L245 164Z",ink)
line("M236 142Q358 109 461 112Q562 104 671 111",ink,2)
for x in range(254,669,22):
    y=119+((x-546)/99)**2*2.25
    line(f"M{x} {y:.1f}v-10",ink,1.5)
path("M434 174H492L484 181L479 217L490 223H431L442 216L443 181Z","#3e5350")
for yy in (180,187,197,206,215):
    line(f"M443 {yy}h34m-24 0v5","#a09c82",1)
line("M432 225q20 4 58 -1",ivory,1)
reed(73,246,.78)
end()
# III. A squall. The two slim posts meet the fixed shadow.
group(2*STEP)
for k in range(118):
    x=R.randint(10,685); y=R.randint(5,216)
    line(f"M{x} {y}l-5 9", "#617f7d",.7)
pine(98,193,.85,-1)
boat(473,224,1,"cover")
reed(697,248,1.1); reed(742,251,1.48)
end()
# IV. A keeper's jetty and a lantern big enough to read inside the frame.
group(3*STEP)
path("M0 219Q38 195 89 191Q142 180 187 185L218 179L284 188L357 194L391 204L416 207L416 222Q305 226 0 249Z","#425c55")
hut(160,186,1.22,True); pine(57,188,.9,-1)
pier(385,212,1.14)
person(409,207,.99,"#b76a45",True)
# The bow noses under the far jetty; the child's reaching hand meets the glass.
path("M475 222Q508 229 548 224Q573 221 585 213Q577 230 554 234Q509 237 486 230Z",ink)
path("M482 225Q526 233 568 225Q556 231 511 230Z","#ae734b")
raw('<g transform="translate(495 225) scale(-.70 .70)">')
person(0,0,1,rust,True)
end()
path("M438 176H489L485 207L476 215H450L442 206Z",ink)
path("M443 178H483L479 202L473 208H452L448 202Z","#e6bc74")
line("M455 178l3 29M473 176l-3 33", "#6b5a42",1.7)
path("M460 201q-3 -5 4 -14q-1 8 3 9q2 4 -1 7Z","#fff0b5")
reed(109,226,.99)
end()
# V. The light travels at the bow. Distinct warm reflection on night water.
group(4*STEP)
hut(697,192,.86,True); hut(747,194,1.03,True)
pine(777,194,.65,-1)
pier(667,199,.85)
for k in range(32):
    yy=241+k*1.75
    delta=R.uniform(-10,10)
    ww=R.uniform(3,18)*(1+k/27)
    line(f"M{470+delta-ww/2:.1f} {yy:.1f}q{ww*.4:.1f} -1 {ww:.1f} -.4","#e8c783",R.uniform(.75,1.7))
boat(404,237,.95,"lamp")
line("M431 174L431 234M494 172L488 225","#344c49",2)
for x,s in [(96,.8),(19,1.5),(762,.95)]:
    reed(x,272,s)
end()
# Small foreground islands help stitch consecutive, overlapping compositions.
for x,w,y in [(743,88,256),(1453,118,234),(2275,125,273),(2939,115,252),(3740,102,258)]:
    group(x,y)
    path(f"M{-w} 0Q{-w*.6:.1f} -7 {-w*.38:.1f} -6Q-5 -20 38 -9L{w} -1Q{w*.5:.1f} 5 14 5Q-33 3 {-w} 0Z","#365653")
    reed(-8,-8,.55)
    end()
rect(0,0,LENGTH,HEIGHT,"url(#fiber)")
raw('</svg>')
(ROOT/"assets/river.svg").write_text("".join(parts))
(ROOT/"assets/shadow.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="300" preserveAspectRatio="none" viewBox="0 0 800 300"><path d="{MASK}" fill="{ink}"/></svg>')
