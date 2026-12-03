"""Original printmaking-style vector plates. No fonts or remote images in the artwork."""
import math
import random

INK = '#173f42'
NIGHT = '#17494b'
DARK = '#102f34'
TEAL = '#649d91'
MINT = '#a6c7af'
MILK = '#efe7c8'
PINK = '#e98a70'
CORAL = '#ed704f'
GOLD = '#efd194'
RUST = '#b9503f'


def shape(points, fill, attrs=''):
    pts = ' '.join(f'{x:.1f},{y:.1f}' for x,y in points)
    return f'<polygon points="{pts}" fill="{fill}" {attrs}/>'


def path(d, fill='none', stroke='none', width=1, attrs=''):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {attrs}/>'


def line(x,y,x2,y2,color,width=1):
    return path(f'M{x:.1f} {y:.1f}L{x2:.1f} {y2:.1f}',stroke=color,width=width)


def circle(x,y,r,color):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'


def quad_grid(corners, nx, ny, ink):
    a,b,c,d = corners
    def mix(p,q,t): return tuple(v+(w-v)*t for v,w in zip(p,q))
    result = [shape(corners,ink[0])]
    for i in range(1,nx):
        result.append(line(*mix(a,b,i/nx),*mix(d,c,i/nx),ink[1],.85))
    for i in range(1,ny):
        result.append(line(*mix(a,d,i/ny),*mix(b,c,i/ny),ink[1],.85))
    return ''.join(result)


def palm(x,y,s):
    return f'<g transform="translate({x} {y}) scale({s})">' + ''.join([
        path('M-3 0Q0 -38 11 -70L14 -71Q6 -39 7 0Z',DARK),
        path('M12 -69Q-12 -94 -38 -75Q-17 -81 1 -66Q-27 -76 -41 -55Q-19 -67 7 -62Q-13 -60 -19 -39Q-8 -55 13 -63Q26 -44 21 -28Q36 -44 19 -67Q43 -66 52 -45Q52 -72 22 -72Q40 -83 56 -76Q39 -90 16 -75Q22 -94 36 -96Q16 -99 12 -77Q2 -91 -12 -89Q4 -81 12 -69Z', DARK),
    ]) + '</g>'


def skyline():
    rng = random.Random(1228)
    art = [shape([(0,0),(720,0),(720,420),(0,420)],NIGHT)]
    # Sparse horizontal cuts leave the night sky open around its moon.
    for _ in range(125):
        x,y = rng.randrange(720),rng.randrange(5,131)
        length = rng.choice((1,2,2,3,4))
        art.append(line(x,y,x+length,y-.4,TEAL if length<4 else MILK,.8))
    for x,y in [(53,41),(188,56),(358,29),(473,69),(666,37)]:
        art.append(path(f'M{x-3} {y}l3 -.8 1 -4 .7 4 3 .8 -3 1 -1 4 -.7 -4z',MILK))
    art.append(path('M0 133L0 119 24 118 24 111 42 111 42 104 64 105 65 122 87 122 87 118 104 118 104 127 120 127 120 99 141 99 141 108 153 108 153 120 174 119 174 112 195 112 195 118 212 117 213 108 233 107 234 116 249 117 249 104 270 104 271 121 292 121 292 111 322 111 322 120 344 121 344 107 365 106 365 115 387 114 387 105 405 105 405 117 433 119 433 109 455 108 455 116 480 116 480 111 503 110 503 119 527 120 527 108 544 108 544 117 568 118 568 109 589 109 590 122 625 121 625 114 653 114 653 122 720 119 720 175 0 175Z',DARK))
    for x in (30,36,124,129,136,179,186,217,224,254,260,350,359,490,535,577,583,634,641):
        art.append(line(x,119 if x%2 else 114,x+2.2,119 if x%2 else 114,GOLD,1.8))
    art += [palm(654,154,.97),palm(685,153,.61)]
    # Slender pool fencing follows the courtyard horizon.
    for x in range(-9,738,16):
        y = 161 - .06*x
        art.append(line(x,y,x,y-16,TEAL,1.3))
    art += [path('M0 145l720 -43 M0 151l720 -43',stroke=TEAL,width=1.2)]
    return art


def ground():
    art=[path('M0 163L720 122V420H0Z',MINT)]
    rng=random.Random(27)
    for _ in range(100):
        x,y = rng.randrange(720),rng.randrange(137,420)
        art.append(line(x,y,x+rng.randrange(2,7),y-1,TEAL,1.1))
    for i in range(12):
        x = i*78-120
        art.append(line(x,151,x-330,420,TEAL,1))
    art += [shape([(-100,226),(446,138),(820,235),(174,445)],MILK),
            shape([(-85,236),(445,150),(782,237),(172,429)],INK),
            quad_grid([(-68,235),(445,155),(444,201),(-41,293)],24,4,(TEAL,INK)),
            quad_grid([(445,155),(745,237),(698,257),(444,201)],17,4,(PINK,RUST)),
            quad_grid([(-41,293),(444,201),(698,257),(170,410)],18,12,(MINT,TEAL))]
    # Lane stripes rest on the dry pool floor.
    a,b,c,d=(-41,293),(444,201),(698,257),(170,410)
    def interpolate(p,q,t): return [v+(w-v)*t for v,w in zip(p,q)]
    for t in (.18,.49,.80):
        p,q=interpolate(a,d,t),interpolate(b,c,t)
        start,end=interpolate(p,q,.08),interpolate(p,q,.91)
        art += [line(*start,*end,TEAL,4), line(end[0]-3,end[1]-4,end[0]+6,end[1]+3,TEAL,3)]
    art.append(path('M-45 293L444 201L697 257L677 262L443 213L-32 307Z',INK,attrs='opacity=".34"'))
    art.append(path('M-62 237L444 155L745 237',stroke=MILK,width=2))
    # Near coping and a brick face in the foreground.
    art += [path('M167 418L720 245L720 271L244 420Z',PINK),
            path('M214 420L720 260',stroke=RUST,width=1.3)]
    for x in range(248,757,26):
        y=420-(x-248)*.314
        art.append(line(x,y,x-8,y-13,RUST,1.1))
    # A slatted starting stand and diving board, horizontally projecting into the pool.
    art += [path('M21 169L83 160L69 152L10 159Z',MILK),
            path('M21 169L83 160V196L21 207Z',INK),path('M10 159L21 169V207L10 195Z',DARK)]
    for x in range(25,83,7):
        y=170-(x-21)*.15
        art.append(line(x,y,x,y+32,TEAL,1.3))
    art += [path('M18 157L108 144L132 149L36 165Z',PINK),path('M36 165L132 149V154L36 170Z',RUST)]
    # Water pipe inlet and fixed drain; three horizontal slots make the last moon legible.
    art += [path('M59 212L113 203Q124 202 125 213L125 221L117 223L117 214Q117 211 112 212L60 220Z',INK),
            path('M63 213L111 205',stroke=MILK,width=1.4),
            '<ellipse cx="383" cy="298" rx="20" ry="6" transform="rotate(-13 383 298)" fill="'+INK+'"/>']
    for j in (-1,0,1): art.append(line(373+j*5,298,380+j*5,299,TEAL,1.3))
    return art


def ladder():
    art=[]
    for offset in (0,27):
        rail=f'M{518+offset} {173+offset*.27:.1f} v-27 q1 -11 8 -10 q7 1 7 10 v47'
        art += [path(rail,stroke=INK,width=6,attrs='stroke-linecap="round"'),
                path(rail,stroke=MILK,width=2.6,attrs='stroke-linecap="round"')]
    for j in range(3):
        art.append(line(533,163+j*13,560,170+j*13,MILK,2.7))
    return ''.join(art)


def moon(x,y,r,flat=1):
    return f'<g transform="translate({x} {y}) scale(1 {flat})">' + circle(0,0,r,CORAL) + ''.join(
        path(f'M{-r*.58:.2f} {yy:.2f}q{r*.35:.1f} {-r*.11:.1f} {r*.49:.1f} {-r*.05:.1f}', stroke=PINK,width=1.25)
        for yy in (-r*.5,-r*.32,r*.62)) + '</g>'


WATER = [
 'M119 223q3 0 4 -2l1 6q-2 8 -6 3q-2 -2 1 -7z',
 'M119 223l4 -1q4 9 -1 21q-3 6 -1 11q-7 -5 -3 -15q3 -7 1 -16z',
 'M119 223l4 -1q3 10 -1 22q-6 17 9 18q12 2 27 -2q-14 9 -29 9q-20 0 -14 -22q6 -15 4 -24z',
 'M120 223q5 1 2 15q-4 17 7 22q22 8 53 -8q33 -18 58 -9q-20 0 -40 15q-37 27 -67 17q-27 -7 -18 -28z',
 'M118 239q-2 24 20 26q35 3 73 -21q39 -26 60 -23q-18 8 -18 18q4 9 19 8q-14 13 -34 9q-16 -3 -37 10q-40 23 -70 10q-19 -8 -13 -37z',
 'M146 275q36 1 78 -26q40 -30 67 -31q28 -2 47 14q-24 -9 -34 6q-8 15 14 16q-12 13 -36 6q-24 -8 -48 9q-43 23 -88 6z',
 'M221 272q41 -27 77 -20q39 11 71 25q17 9 25 17q-14 -6 -32 -8q-45 -4 -63 -14q-24 -12 -53 -5z',
 'M350 293q22 -5 37 -2q16 5 9 9q-10 5 -26 4q20 -3 19 -7q-2 -4 -20 -3z',
]


def water(frame):
    s = [path(WATER[frame],CORAL)]
    cuts=[[],[(121,236,121,241)],[(120,252,123,257)],[(139,268,157,266),(174,262,189,254)],
          [(145,270,164,267),(197,257,221,242),(233,238,243,233)],
          [(194,270,214,260),(234,248,253,235),(268,231,286,225)],
          [(274,258,287,258),(311,263,326,268),(350,277,361,282)],[(376,296,386,295)]]
    for x,y,x2,y2 in cuts[frame]: s.append(line(x,y,x2,y2,MILK,2))
    if frame in (3,4,5):
        for j in range(frame-1):
            x=132+frame*29+j*8
            y=240-frame*2-(j%2)*5
            s.append(path(f'M{x} {y}q2 -5 4 -4q3 3 -4 4z',CORAL))
    return ''.join(s)


def ibis(x,y,pose,scale,band):
    # Long legs, crescent beak and bent neck remain recognizable in profile at print size.
    legs=[(-4,11, 1,15),(0,16,5,9),(-6,15,7,14),(1,10,6,16)][pose%4]
    a,b,c,d=legs
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({scale:.3f})">' + ''.join([
      path(f'M-6 -6l{a} {b}l-4 3h8 M0 -5l{c} {d}l4 2h-7',stroke=INK,width=1.8),
      path('M-23 -15Q-15 -21 -6 -17Q6 -14 8 -20Q6 -28 12 -33Q18 -37 22 -33L23 -30Q15 -30 15 -25Q21 -12 9 -6Q-6 0 -16 -10L-25 -9L-18 -14Z',MILK,INK,1),
      path('M-22 -14Q-11 -22 3 -13Q-9 -8 -18 -11Z',TEAL),
      path('M20 -33Q32 -32 34 -22Q28 -28 20 -30Z',INK),
      path('M11 -28L17 -30L16 -26L11 -24Z',band),
      circle(18,-32,.9,INK)]) + '</g>'


def flock(frame):
    poses=[
      [(88,285),(46,300),(7,315)],[(121,283),(83,295),(39,309)],
      [(163,277),(126,287),(82,300)],[(209,269),(174,282),(133,293)],
      [(253,264),(218,275),(181,285)],[(289,258),(259,270),(226,280)],
      [(307,250),(291,271),(262,283)],[(324,245),(325,266),(320,289)]]
    return ''.join(ibis(x,y,frame+j,.97+j*.06,(CORAL,RUST,GOLD)[j])
                   for j,(x,y) in enumerate(poses[frame]))


MOON=[(538,57,34,1),(538,77,32,1),(539,109,29,1),(545,142,24,.98),
      (548,173,20,.93),(514,220,20,.85),(451,263,19,.68),(383,295,17,.39)]


def image(track,frame):
    art=skyline()
    if track!='moon': art.append(moon(538,57,34))
    elif frame<3: art.append(moon(*MOON[frame]))
    art.extend(ground())
    if track=='water': art.append(water(frame))
    if track=='queue': art.append(flock(frame))
    if track=='moon' and frame>=3: art.append(moon(*MOON[frame]))
    art.append(ladder())
    return ''.join(art)
