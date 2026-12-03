"""Original SVG drawings. Local coordinates for reusable poses, props and sets."""
from math import sin, cos, pi

INK='#172c35'
NIGHT='#223c44'
SEA='#416168'
BLUE='#718f8b'
BRASS='#c19c60'
GOLD='#edcc8c'
PAPER='#eedcba'
PEACH='#d9a37e'
CLAY='#ad705a'
RUST='#ae5842'
RED='#d27959'
MILK='#f4e7cc'


def path(d, fill, stroke='none', w=2):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def line(d, color, w=2):
    return path(d,'none',color,w)


def box(x,y,w,h,c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'


def oval(x,y,rx,ry,c,stroke='none',w=1):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" stroke="{stroke}" stroke-width="{w}"/>'


def group(s,tx=0,ty=0,sx=1,sy=None,rotate=0):
    return f'<g transform="translate({tx:.3f} {ty:.3f}) rotate({rotate:.3f}) scale({sx:.4f} {(sx if sy is None else sy):.4f})">{s}</g>'


def ease(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)


def ticks(x,y,n,step,c):
    return ''.join(line(f'M{x+i*step} {y}l4 -9',c,1.4) for i in range(n))


def wall():
    s=box(0,0,800,450,'url(#wall)')
    for x in range(20,830,77):
        s+=box(x,0,3,450,INK)+box(x+4,0,1.6,450,BLUE)
    for y in (25,31,351,357):
        s+=box(0,y,800,2,BRASS)
    return s


def cab():
    s=wall()+box(0,322,800,9,NIGHT)+box(0,322,800,2,BRASS)
    for x in (60,680):
        s+=box(x,61,60,192,NIGHT)+box(x+3,64,54,186,BRASS)+box(x+6,67,48,180,SEA)
        s+=line(f'M{x+12} 232V90l18 -15 18 15v142l-18 10z',BRASS,1.2)
    return s


def uniform():
    s=path('M43 450Q65 388 188 357L271 325 402 324 537 352Q622 372 695 450Z',INK)
    s+=path('M109 450Q155 392 250 369L282 346 325 450Z',SEA)
    s+=path('M122 442l132 -61 -26 36 -71 33z',NIGHT)
    s+=path('M265 342l85 60 47 -67 50 19 -65 96h-70z',BRASS)
    s+=path('M278 333l70 59 43 -65 43 12 -67 107h-39l-69 -88z',NIGHT)
    s+=line('M270 358l74 65 65 -82',BLUE,2)
    s+=path('M467 365l66 16 -23 12 -64 -18z',BRASS)
    s+=line('M476 372l34 9',GOLD,2)
    for x,y in ((345,435),(369,408)):
        s+=oval(x,y,6,6,BRASS)+oval(x-2,y-2,2,1.6,GOLD)
    return s


def head(a):
    # Pivot sits behind the jaw. The cap brim descends over the eyes during the dip.
    s=path('M258 176Q248 89 321 70Q419 41 471 114L466 221 445 259 430 317Q403 369 353 369Q310 364 279 311L254 248Z',CLAY,INK,4)
    s+=path('M283 186Q311 132 375 132Q425 132 455 157L449 208 436 234 441 251 430 276 421 307 405 332 382 345 357 344 327 322 302 283 283 260Z',PEACH)
    s+=path('M392 160l45 8 -3 28 -15 29 10 24 -18 22 -8 27 -22 21 -28 -4 -19 -20 20 34 26 14 22 -6 25 -24 16 -36 9 -44 -1 -49 12 -38z',CLAY)
    s+=path('M251 172q-14 -95 60 -114 97 -30 157 50l-3 66 -18 -14 -15 -32q-48 3 -88 26l-39 38 -10 29 -21 8z',INK)
    s+=path('M282 200q-21 -28 -33 -8 -9 17 8 50 10 21 29 13l8 -23z',PEACH,INK,2.4)
    s+=line('M258 204q9 -12 19 13l-8 9 7 10',CLAY,3)
    s+=path('M272 164q16 -12 38 -14l-15 31 -7 30 -12 -5z',NIGHT)
    s+=path('M296 189q16 -15 47 -7l8 5 -11 1 -28 -2z',INK)
    s+=path('M399 174q21 -9 39 4l-4 4 -19 -5 -17 5z',INK)
    s+=line('M307 199q15 -8 31 0m64 -8q13 -6 28 1',INK,2.7)
    s+=oval(327,198,3.8,3,INK)+oval(423,191,3.6,3,INK)
    s+=line('M354 191q3 22 -5 42l-7 10q3 6 13 5m14 -1 9 -3',CLAY,3.1)
    s+=line('M393 210l-6 12m-69 0 11 4m83 -26 10 1',CLAY,1.7)
    s+=line('M343 282q20 -7 43 -8l12 1',INK,3.2)+line('M355 290l24 -3',CLAY,1.6)
    s+=line('M305 261q8 26 18 40m71 16 13 -9',CLAY,2.0)
    # Uniform cap: crown, gold piping, enamel staff badge and broad peaked bill.
    s+=path('M235 151l-27 -56q5 -24 81 -43 98 -30 169 2l34 27q-6 25 -33 49l-24 17z',NIGHT,INK,5)
    s+=path('M215 91q67 -38 153 -41 62 -4 90 12 -62 -11 -114 7l-96 41z',SEA)
    s+=path('M235 127q107 -47 241 -28l-9 31q-93 -8 -217 33z',INK)
    s+=line('M241 132q109 -42 229 -25',BRASS,3)
    s+=path('M244 160q102 -42 226 -37l43 10q-20 17 -75 17 -100 -3 -173 27z',INK)
    s+=line('M293 161q86 -24 172 -21',SEA,1.6)
    s+=oval(374,106,10,14,BRASS,INK,2)+path('M374 97l5 8 -5 9 -5 -9z',GOLD)
    s+=oval(258,147,5,5,BRASS)
    return f'<g transform="rotate({a*3.7} 280 310) translate(0 {a*13})">{s}</g>'


def portrait(t):
    a=ease((t-.12)/.34)*(1-ease((t-.48)/.37))
    s=cab()+path('M583 0h111L511 450H396z','#557374')
    s+=box(617,97,57,89,INK)+box(620,99,51,84,BRASS)+box(625,104,41,74,NIGHT)
    s+=oval(645,128,10,10,BRASS)+line('M639 129l6 -7 6 7',INK,2)+oval(645,155,9.5,9.5,SEA)
    s+=path('M306 286l79 -10 17 51 -51 53 -57 -43z',CLAY)
    return s+uniform()+head(a)


def wheel(x,y,r):
    return oval(x,y,r,r,INK)+oval(x,y,r*.64,r*.64,BLUE)+oval(x,y,r*.44,r*.44,NIGHT)+oval(x,y,r*.16,r*.16,BRASS)


def wheelbarrow(dx):
    s=wheel(167,359,23)+wheel(347,359,23)
    s+=line('M115 294l25 43h251l15 -143h30',INK,13)+line('M140 337h246l13 -135h30',BRASS,3)
    for x,y,w,h in ((111,261,127,64),(242,248,116,77),(159,201,156,61)):
        s+=box(x,y,w,h,BRASS)+path(f'M{x} {y}l18 -12h{w}l-18 12z',GOLD)
        s+=path(f'M{x+w} {y}l18 -12v{h}l-18 12z',CLAY)+box(x+w*.43,y,w*.13,h,PAPER)
        s+=line(f'M{x+10} {y+h-12}h17m-17 -4h12',INK,1.5)
    return group(s,dx)


def flower(x,y,k=1):
    s=''
    for i in range(7):
        p=path('M0 0q-17 -10 -12 -24l11 3 8 -7q10 15 -7 28z',PAPER,RUST,1.7)
        s+=f'<g transform="rotate({i*360/7})">{p}</g>'
    return group(s+oval(0,0,6,6,GOLD,INK,1.2),x,y,k)


def posy():
    s=line('M-44 -56L2 33 50 -60M8 -57L2 33',SEA,4)
    s+=path('M0 25q-38 -22 -40 -46 28 4 40 46zm7 -13q32 -43 58 -38 -14 27 -58 38z',SEA)
    s+=flower(-42,-50,1)+flower(7,-67,1.1)+flower(46,-46,.9)
    s+=path('M-3 26q-28 -12 -30 5 8 10 31 1 20 -20 31 -13 3 11 -24 15l22 23 -13 -1 -11 -19 -9 25 -10 2z',RED,INK,1.4)
    return s


def hand():
    # A left-facing hand in three-quarter profile; cuff forms a clean cut at the wrist.
    return (path('M124 13L84 5 61 -7Q53 -11 49 -5L46 1 15 -5Q7 -6 7 -1l2 5 19 7 -39 -3q-9 -1 -10 4 -1 5 8 7l29 8 -20 -2q-8 -1 -8 4 0 5 8 8l26 8q20 7 38 1l21 -8 43 15z',PEACH,INK,2.6)
            +line('M9 17l21 6m-28 6 23 6m23 -30 16 11',CLAY,1.6))


def doorway(opening):
    left=400-146*opening; right=400+146*opening
    s=''
    for x,w in ((247,max(0,left-247)),(right,max(0,553-right))):
        s+=box(x,68,w,307,NIGHT)
        if w>12:
            s+=box(x+5,72,max(w-10,0),297,SEA)
            for y in (86,180,339,347):s+=box(x+5,y,w-10,1.3,BRASS)
    return s


def lobby():
    s=box(0,0,800,450,'url(#lobby)')+box(0,273,800,5,BRASS)+box(0,279,800,62,NIGHT)
    for x in (31,124,641,747):
        s+=box(x,0,3,276,BRASS)+box(x+6,0,1,270,NIGHT)
    s+=path('M0 344h800v106H0z','#63807d')
    for xx in range(-700,1500,144):s+=line(f'M400 289L{xx} 450',NIGHT,2)
    for yy in (351,371,402,443):s+=line(f'M0 {yy}h800',NIGHT,2)
    s+=box(229,47,342,333,INK)+box(238,55,324,320,BRASS)+box(247,67,306,309,INK)
    s+=box(254,73,292,300,SEA)+box(265,85,269,239,'url(#wall)')+box(265,282,269,7,BRASS)
    s+=path('M254 372l13 -47h265l14 47z',NIGHT)+line('M247 376h307',PAPER,3)
    # A fan-shaped floor indicator crowns the car.
    s+=path('M337 50a65 42 0 0 1 126 0z',BRASS,INK,3)+path('M346 47a55 33 0 0 1 108 0z',NIGHT)
    for i in range(7):
        ang=pi+(i+1)*pi/8
        s+=line(f'M{400+44*cos(ang)} {46+26*sin(ang)}l{5*cos(ang)} {4*sin(ang)}',GOLD,2)
    s+=box(584,164,24,64,INK)+box(587,168,18,56,BRASS)+oval(596,185,5,5,INK)+oval(596,206,5,5,INK)
    return s


def needle(t):
    return f'<g transform="rotate({-49+61*ease(t)} 400 46)">'+path('M398 46l2 -30 3 30z',RED)+oval(400,46,3,3,GOLD)+'</g>'


def crate_detail(t):
    # Parcel label fills the frame, thumb stopping the sheet as a clock hand taps it.
    s=box(0,0,800,450,'url(#cargo)')
    for y in (17,91,168,246,319,391):s+=line(f'M0 {y}l800 -15',CLAY,3)
    s+=path('M105 86l477 -36 59 298 -461 47z',NIGHT)
    a=path('M116 73l473 -19 27 284 -476 30z',PAPER,INK,3)
    a+=path('M145 104l178 -8 1 13 -177 9z',INK)
    # In-world shipping pictograms: upright crate, route, check boxes, punched slots.
    a+=path('M152 154l64 -18 58 10 -65 20zM152 158l54 13v60l-51 -18zM211 171l60 -18v59l-59 20z',BRASS,INK,2)
    a+=line('M180 200v-21m-7 8 7 -9 7 12M293 149l123 -6m-122 19 96 -6m-95 42 229 -11m-226 28 202 -11m-198 30 226 -10',SEA,3)
    for y in (262,283,305): a+=path(f'M174 {y}l12 -1 1 12 -12 1z','none',SEA,1.8)+line(f'M196 {y+4}l92 -4',SEA,2)
    a+=line('M360 298l26 -26 35 20 50 -39',RUST,3)
    for x,y in ((360,298),(386,272),(421,292),(471,253)):a+=oval(x,y,4,4,RUST)
    for x,h in ((493,3),(500,2),(506,5),(514,2),(520,2),(526,4),(535,3),(542,6),(551,1)): a+=box(x,278,h,25,INK)
    s+=group(a,0,3*(1-ease(t*4)))
    # A pocket watch is tied to the uniform, on top of the dispatch form.
    # Three tightening taps are followed by a held beat long enough to read the dial.
    s+=line('M464 176q68 -72 145 -40 45 14 82 -23',INK,6)+line('M464 176q68 -72 145 -40 45 14 82 -23',BRASS,3)
    s+=oval(460,179,13,15,'none',BRASS,5)+box(451,185,18,12,BRASS)
    s+=oval(451,247,65,64,INK)+oval(451,244,61,61,BRASS)+oval(451,244,53,53,PAPER,INK,2)
    for i in range(12):
        a=i*pi/6-pi/2
        s+=line(f'M{451+42*cos(a)} {244+42*sin(a)}L{451+49*cos(a)} {244+49*sin(a)}',INK,3)
    s+=line('M431 229l20 15 2 -38',INK,4)
    sec=(-.35+.42*t)*pi
    s+=line(f'M451 244l{43*sin(sec)} {-43*cos(sec)}',RUST,2.5)+oval(451,244,4,4,INK)
    def lift(begin,end):
        return sin(pi*max(0,min(1,(t-begin)/(end-begin))))**2
    dy=-33*(lift(.04,.23)+lift(.25,.42)+lift(.44,.57))
    palm=path('M790 54l-79 52 -67 14 -63 38 -70 25q-15 6 -12 14 4 8 18 5l76 -19 42 -16 -47 33q-9 7 -4 13 4 5 14 -1l58 -28q30 -7 53 -32l88 -29z',PEACH,INK,3)+line('M589 181l50 -30m-50 52 44 -26',CLAY,2)
    palm+=path('M719 83l180 -122 45 145 -198 57 -44 -62z',NIGHT)+line('M712 104l32 45',BRASS,4)
    return s+group(palm,-44+39*ease((t-.72)/.2),35+dy)


def flower_detail(t):
    s=cab()+path('M0 0h210L89 450H0z',NIGHT)
    s+=line('M98 0L22 450m122 -450L63 450',BRASS,2)
    b=ease(t)
    s+=group(posy(),332+49*b,255-24*b,2.5,rotate=-12+12*b)
    arm=group(hand(),0,0,1.38)+path('M115 14l54 -2 93 17 69 16v75L160 62z',MILK,INK,2.2)
    arm+=line('M160 11q-14 25 -9 46m18 -45q-13 27 -8 45',BRASS,2)
    arm+=path('M180 15q55 4 86 21l65 15v41l-125 -29z',PAPER)
    return s+group(arm,350+49*b,271-24*b,1.8,rotate=7)


def chair():
    # Seat and back on four tubular legs; the worn notch on the upper left recurs in close-up.
    return (line('M-44 -92l10 147m83 -145 -8 145m-63 -61 -15 59m66 -59 11 59',INK,7)
            +line('M-42 -90l10 142m79 -135 -7 139',BRASS,1.5)
            +path('M-47 -100q28 -11 93 -7l-1 37 -87 7z',BRASS,INK,3)
            +path('M-39 -93l13 -4 -4 7z',PAPER)
            +line('M-33 -77l68 -5',CLAY,1.6)
            +path('M-31 -21l68 -4 19 15 -90 8 -13 -8z',BRASS,INK,3)
            +path('M-46 -9l12 9 90 -7v5l-92 9 -10 -11z',CLAY,INK,2))


def chair_detail(t):
    s=cab()+path('M0 374l800 -25v101H0z',SEA)
    b=ease((t-.12)/.63); r=-13+13*b
    s+=group(chair(),375,420,2.95,rotate=r)
    # Guard's unseen arm ends in the same navy cuff with gold braid as the wide shot.
    sleeve=group(hand(),0,0,1.16)+path('M124 7l270 -69 9 119 -267 -3z',NIGHT,INK,3)+line('M151 4l12 51m-6 -53 13 52',BRASS,3)
    return s+group(sleeve,419+24*b,107-8*b,1.54,rotate=-8+6*b)


def attendant():
    return (path('M-23 -128l28 -9 18 22 3 45 -9 59 -10 7 -7 -58 -6 59 -17 3 1 -90z',NIGHT,INK,2)
            +path('M-21 -8l14 -1 2 8 -27 1q-1 -5 11 -8zm30 -1l11 -3 13 10 -23 1z',INK)
            +path('M-19 -153q2 -18 18 -18 18 2 17 20l-4 17 -13 7 -16 -13z',PEACH,INK,1.5)
            +path('M-21 -157l-5 -12q14 -14 38 -9l8 7 -4 8 9 2 -1 3z',NIGHT,INK,2)
            +line('M-23 -165l37 -5',BRASS,2)
            +line('M-13 -130l13 12 9 -15m-7 20 -1 36',BRASS,1.5)
            +oval(6,-150,1.5,1.3,INK))


def bouquet_pass(t):
    s=lobby()+needle(1)+group(attendant(),305,363,.91)+doorway(1)
    x=950-1070*ease(t)
    # Veil, lapels and a pair of joined hands travel on the same axis as the freight.
    groom=path('M-86 -121q1 -23 16 -30 15 -5 26 13l6 21 -9 10 -21 -2z',CLAY,INK,2)+path('M-88 -133q8 -28 28 -24 18 2 21 20l-14 -7 -28 15z',INK)
    groom+=path('M-65 -110l20 2 26 53 11 55h-73l-5 -68z',NIGHT,INK,2)+path('M-61 -107l12 25 3 -22z',PAPER)
    bride=path('M-9 -123q1 -21 18 -23 18 0 20 19l-5 18 -19 6z',PEACH,INK,2)
    bride+=path('M-13 -124q-5 -27 21 -29 26 1 28 24l-12 1 -5 -11 -20 8z',INK)
    bride+=path('M20 -147q30 -6 58 64l23 32 -58 -13 -22 -45z',PAPER,BRASS,2)
    bride+=path('M2 -106q12 2 21 -5l14 46 31 65h-81l18 -61 -16 -31z',MILK,INK,2)
    bride+=line('M2 -98l15 8 9 -13',BRASS,1.6)+path('M4 -98l-13 26 -30 5 4 7 42 -5 11 -25z',PEACH,INK,1.4)
    bride+=group(posy(),-32,-66,.48)
    s+=group(groom+bride,x,390,2)
    return s


def freight_pass(t):
    s=lobby()+needle(1)+group(attendant(),305,363,.91)+doorway(1)
    # The load waits in the doorway until the reaction cut. The porter leans into a quick restart.
    release=ease((t-.12)/.73)
    x=124-695*release
    s+=group(wheelbarrow(0),x,54,.96)
    porter=path('M473 114q7 -19 23 -15 14 3 11 21l-9 11 -18 -4z',CLAY,INK,2)
    porter+=path('M468 111l3 -12 27 -8 13 9 -3 9 -46 9z',INK)
    porter+=path('M479 127l20 1 26 52 -7 56 -64 6 -9 -51z',SEA,INK,3)+path('M456 231l65 -4 -1 69 28 42 -16 6 -44 -49 -8 -39 -9 44 -26 42 -16 -5 23 -57z',NIGHT,INK,3)
    porter+=path('M473 150l-16 32 -45 14 1 12 61 -9 24 -39z',SEA,INK,3)+path('M414 194l-13 3 -6 8 5 4 17 -5z',PEACH)
    lean=5*sin(pi*ease((t-.1)/.6))
    return s+group(f'<g transform="rotate({-lean} 452 338)">{porter}</g>',x,55,.96)


def elder_legs(step,seat):
    # Hip is local (0,-63); feet travel back towards the seat as knees fold.
    s=''
    for i,(k,shade) in enumerate(((-1,INK),(1,NIGHT))):
        knee_x=-4+k*9*sin(step)*(1-seat)-20*seat
        knee_y=-31+3*k*cos(step)*(1-seat)-8*seat
        foot_x=k*15*sin(step)*(1-seat)-16*seat+i*8
        foot_y=-max(0,k*cos(step))*5*(1-seat)-25*seat
        s+=line(f'M{k*6} -65 Q{knee_x} {knee_y-5} {knee_x} {knee_y}L{foot_x} {foot_y}',shade,7)
        s+=path(f'M{foot_x+3} {foot_y-2}l1 5h-15q-3 -3 4 -5z',INK)
    return s


def elder(step,seat):
    s=elder_legs(step,seat)
    s+=path('M-15 -108q7 -13 22 -9l15 22 6 33 -3 9 -47 -2 2 -32z',RUST,INK,2)
    s+=path('M9 -106q10 13 12 41l-10 7 -5 -43z',RED)
    s+=path('M-24 -124q-1 -18 17 -24 19 -4 24 16l-2 14 -9 9 -13 1 -9 -10 -8 -2z',PEACH,INK,1.5)
    s+=path('M-24 -128q-2 -22 19 -25 17 -1 23 11l6 13 -11 3 -6 -12q-12 7 -26 10z',PAPER,INK,2)
    s+=oval(18,-130,7,8,PAPER,INK,1.4)+line('M-24 -125l14 -1 3 4',INK,1.4)
    s+=path('M-11 -109l16 -5 6 7 -10 7 -6 -4 -8 14 -8 -1z',GOLD,INK,1)
    lean=sin(step)*4*(1-seat)
    s+=line(f'M-35 -78q-8 -10 -10 -2l{-7+lean} {79-seat*26}',BRASS,4)
    s+=path('M-5 -102l-11 21 -23 -3 -4 6 30 5 20 -22z',RUST,INK,2)+oval(-40,-80,5,3,PEACH)
    return s


def nearer(s):
    # A stationary, closer corridor angle, held across the door's closure.
    return group(s,-155,-97,1.40)


def reverse(t):
    # Door starts closing, strikes the outstretched hand, yields, and stays held until she sits.
    close_in=ease(t/.19)
    push=ease((t-.23)/.19)
    released=ease((t-.85)/.12)
    opening=1-.39*close_in+.36*push
    door_edge=400-146*opening
    shoulder_x=336+5*close_in-10*push+7*released
    s=lobby()+needle(1)+group(chair(),428,336,.67)
    s+=group(attendant(),shoulder_x,363,.99)
    # A planted rear foot and a bent rather than vertical elbow give the push a direction.
    stance=(1-released)*ease(t/.16)
    s+=path(f'M{shoulder_x+4} 313l14 -3 {10+14*stance} 46 -12 5 -18 -35z',NIGHT,INK,2)
    s+=path(f'M{shoulder_x+13+14*stance} 357l15 -2 8 7 -26 3z',INK)
    s+=doorway(opening)
    # Hand floats free only after the person is seated. Before impact it reaches to meet the edge.
    contact=312-6*ease(t/.16)
    grip=(1-ease((t-.15)/.06))*contact+ease((t-.15)/.06)*door_edge
    grip+=(shoulder_x-4-grip)*released
    palm_y=258+51*released
    elbow_y=277+14*close_in-16*push+17*released
    elbow_x=shoulder_x-19-9*push
    s+=path(f'M{shoulder_x-8} 238 Q{shoulder_x-17} 237 {elbow_x-5} {elbow_y-9} L{grip+9} {palm_y-6}l-5 13 L{elbow_x+2} {elbow_y+1}q6 1 10 -8l12 -28z',NIGHT,INK,2)
    s+=line(f'M{grip+12} {palm_y-6}l-4 12m8 -10 -4 12',GOLD,2)
    # Splayed fingers cross the moving brass edge, adding a light silhouette against the dark door.
    palm=path('M12 -5l-6 -4 -5 -13q-2 -4 -4 -1l3 14 -7 -13q-3 -3 -4 1l6 15 -10 -9q-4 -2 -3 2l9 13 -7 -3q-4 0 -2 3l12 7 13 1z',PEACH,INK,1.4)
    s+=group(palm,grip,palm_y,1-.30*released,rotate=-37*released)
    move=ease((t-.21)/.48)
    seat=ease((t-.68)/.14)
    x=650-222*move
    base=378-13*move+18*seat
    step=move*7*pi
    s+=group(elder(step,seat),x,base+1.3*sin(step*2)*(1-seat),.83)
    return nearer(s)


def establish(t):
    return lobby()+needle(min(1,t*2))+group(attendant(),305,363,.91)+doorway(ease((t-.36)/.55))


def close(t):
    # Final view on the original axis. The woman and the chair are visible until the seam closes.
    return nearer(lobby()+needle(1)+group(chair(),428,336,.67)+group(attendant(),338,363,.99)+group(elder(7*pi,1),428,383,.83)+doorway(.97*(1-ease((t-.12)/.67))))


def svg(body):
    defs="""<defs>
    <linearGradient id="wall"><stop stop-color="#28474d"/><stop offset=".5" stop-color="#587370"/><stop offset="1" stop-color="#2f4a51"/></linearGradient>
    <linearGradient id="lobby" x2=".85" y2="1"><stop stop-color="#617d76"/><stop offset=".65" stop-color="#a6a58a"/><stop offset="1" stop-color="#718980"/></linearGradient>
    <linearGradient id="cargo" x2=".8" y2="1"><stop stop-color="#805c51"/><stop offset="1" stop-color="#b68564"/></linearGradient>
    </defs>"""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450" viewBox="0 0 800 450">{defs}{body}</svg>'
