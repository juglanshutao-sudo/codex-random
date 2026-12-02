"""Original three-plate vector score. Coordinates are in a 960 × 520 design space."""
import math
from random import Random

W, H = 960, 520
NAVY, DEEP, BLUE, TEAL = '#152d43', '#10243b', '#286378', '#4c9192'
CREAM, FOAM, SUN, RED = '#f8e4b8', '#afcfb9', '#f07a47', '#b43e30'

def path(d, fill='none', stroke='none', width=1, extra=''):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>'

def rect(x,y,w,h,fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'

def circle(x,y,r,fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'

def line(x,y,u,v,colour,width=1):
    return path(f'M{x} {y}L{u} {v}',stroke=colour,width=width)

def ripples(x,y,w,count,colour,seed):
    r=Random(seed)
    return ''.join(rect(x+r.uniform(0,w),y+r.uniform(0,46),r.uniform(5,43),r.choice([1.8,2.2,3.8]),colour) for _ in range(count))

def diver():
    # The folded legs, close hands and cap form a single extended figure in profile.
    skin='#f2ca8e'
    return ''.join([
        path('M10 -13 Q-18 -20 -42 -15 L-89 -27 -128 -48 Q-134 -50 -137 -45 L-104 -11 Q-99 -7 -89 -5 L-43 10 10 12Z',skin),
        path('M12 1 Q-8 14 -37 20 L-86 29 -139 32 Q-149 38 -151 34 Q-148 26 -138 21 L-96 10 -50 -8Z','#d99c6d'),
        path('M-33 -14 Q-6 -28 28 -23 Q47 -20 52 -5 L45 13 Q4 15 -35 18 L-52 1Z',NAVY),
        path('M-35 -13 L-27 -17 -14 16 -24 17Z',CREAM),
        path('M35 -16 Q52 -23 72 -24 L108 -39 151 -46 Q157 -45 154 -40 L110 -26 79 -9 48 1Z',skin),
        path('M35 -7 Q50 -9 72 -11 L110 -25 154 -33 Q162 -31 152 -27 L112 -14 72 3 Q52 8 38 7Z','#e6aa7a'),
        path('M44 -18 Q48 -37 64 -37 Q82 -38 87 -25 L83 -16 87 -12 80 -9 Q70 -4 60 -8 L49 -6Z',skin),
        path('M46 -22 Q47 -42 65 -43 Q80 -45 88 -31 L83 -23 Q66 -35 51 -18Z',RED),
        line(79,-22,84,-20,NAVY,2.5)
    ])

def plunge(p):
    a=[rect(0,0,W,H,'#abd1c2'),circle(581,199,156,SUN)]
    # Horizontal chatter remains inside the solar disc, cut like a linoleum block.
    for i in range(12):
        y=204+i*11
        ext=(156**2-(y-199)**2)**.5
        a.append(rect(581-ext,y,2*ext,1+i*.48,'#abd1c2'))
    for x,y,s in [(92,119,1),(164,148,.66),(885,69,.9)]:
        a.append(f'<g transform="translate({x} {y}) scale({s})">'+path('M-22 0 Q-11 -5 0 5 Q8 -7 20 -8 Q9 -1 1 12 Q-10 3 -22 0Z',BLUE)+'</g>')
    a += [path('M0 299 L61 273 85 281 142 260 182 280 231 260 316 288 373 267 446 300 516 274 575 291 639 263 699 279 755 254 815 272 891 242 960 268 V352 H0Z','#75a9a3'),
          rect(0,304,960,216,BLUE),rect(0,303,960,7,CREAM)]
    for i in range(9):
        y=319+i*21
        a.append(path(f'M0 {y} Q240 {y-10} 480 {y} T960 {y+2}',stroke=TEAL,width=2+i*.3))
    a += [ripples(405,308,277,60,'#dfa96c',32), ripples(285,372,570,64,'#7fb6a8',20),ripples(90,440,790,70,'#82b4a6',58)]
    # A distant colonnade and a dark stand bracket the empty pool.
    a += [path('M755 276 L960 243 V263 L755 291Z',NAVY)]
    for i in range(8):
        x=769+i*29;y=274-i*4.6
        a += [path(f'M{x} {y} l6 -1 v31 l-6 1Z',CREAM)]
    a += [path('M750 305L960 271V279L750 311Z',NAVY),
          path('M0 138 L113 138 244 220 331 220 331 229 238 231 108 164 0 164Z',NAVY),
          path('M0 133 L115 133 249 215 333 215 333 220 243 220 112 140 0 140Z',CREAM),
          path('M0 152L0 520 115 520 75 480 75 242 160 195 143 182 65 222 62 162Z',NAVY)]
    for i in range(6):
        a.append(line(5,246+33*i,57,220+33*i,'#577c80',2.4))
    for i in range(11):
        a.append(line(6+i*10,142,13+i*10,147,TEAL,1.7))
    poses=[(452,147,-15),(526,117,-2),(601,157,23),(676,238,52)]
    x,y,rot=poses[p]
    a.append(f'<g transform="translate({x} {y}) rotate({rot})">{diver()}</g>')
    return a

def lane(p):
    a=[rect(0,0,W,H,'#2d707c')]
    # A tilted overhead crop contrasts with the first scene's elevation.
    a.append('<g transform="rotate(-14 480 260)">')
    for y in [-33,115,400,560]:
        a.append(rect(-100,y,1200,6,NAVY))
        for i in range(-3,50):
            a.append(rect(i*29,y-5,19,13,CREAM if i%6<3 else SUN))
    for x in range(-80,1100,65):
        a += [line(x,-100,x,660,'#43848a',1.2)]
    for y in range(-70,630,66):
        a += [line(-100,y,1100,y,'#508b8d',1.2)]
    a += [rect(-50,250,1110,10,'#215467'),rect(121,229,11,52,'#215467')]
    for i in range(15):
        x=42+i*69;y=152+i%3*69
        a.append(path(f'M{x} {y}q13 -9 27 -2t30 -3',stroke='#a2c3ad',width=2.2))
    x=[398,444,489,534][p];y=255
    a.append(f'<g transform="translate({x} {y})">')
    for i in range(4):
        off=i*21
        a.append(path(f'M{-82-off} {-33-off*.43} Q{-147-off} 0 {-82-off} {33+off*.43}',stroke=FOAM,width=3))
    skin='#f5ca96'
    for side in [-1,1]:
        # One arm reaches as its counterpart completes the stroke.
        reach=[(98,-62,58,-88),(45,-99,-13,-81),(-20,-73,-74,-40),(42,-36,101,-37)][(p+(2 if side==1 else 0))%4]
        ex,ey,hx,hy=reach
        a.append(path(f'M22 {side*15} Q{(22+ex)/2} {side*abs(ey)*.75} {ex} {side*abs(ey)} L{hx} {side*abs(hy)}',stroke=skin,width=15,extra='stroke-linecap="round" stroke-linejoin="round"'))
    for s in [-1,1]:
        a.append(path(f'M-31 {s*6}L-84 {s*(10+(p%2)*5)} L-133 {s*(13+(p%2)*7)}',stroke=skin,width=12,extra='stroke-linecap="round"'))
    a += [path('M-50 -13 Q-11 -14 10 -25 Q36 -27 44 0 Q36 26 10 25 Q-12 13 -50 13Z',NAVY),path('M-41 -13L-30 -14 -21 15 -33 14Z',SUN),
          circle(44,0,17,skin),circle(50,0,16,SUN),path('M45 -14Q38 0 45 14',stroke=RED,width=4),'</g></g>']
    return a

def buoy(p):
    a=[rect(0,0,W,H,'#eed7aa'),circle(160,108,73,'#eeb268'),
       path('M0 250L184 186 335 211 504 167 628 200 784 177 960 200 V520H0Z','#99b9ac'),
       path('M0 275L182 240 385 270 553 226 732 252 960 209 V520H0Z','#629899'),
       rect(0,302,960,218,BLUE)]
    for i in range(8):
        y=322+i*25
        a.append(path(f'M0 {y} q60 -11 120 0t120 0t120 0t120 0t120 0t120 0t120 0t120 0',stroke=TEAL,width=3+i*.28))
    a += [ripples(30,370,770,55,'#90b1a2',77),ripples(20,447,840,60,'#84a99e',10),
          path('M0 0H254L196 18H0Z',NAVY),path('M856 0H892V520H861Z',NAVY),
          path('M620 0H913L911 22H634Z',NAVY),path('M676 18L864 104V84L714 15Z',NAVY)]
    for i in range(8):
        a.append(line(871,56+61*i,883,56+61*i,'#718b88',1.8))
    angles=[-14,-4,14,4]; a.append(f'<g transform="rotate({angles[p]} 596 -4)">')
    a += [path('M596 -15L596 83Q596 101 565 107',stroke=NAVY,width=7),
          path('M598 -11L598 80',stroke=CREAM,width=2)]
    a += [f'<circle cx="555" cy="226" r="129" fill="none" stroke="{NAVY}" stroke-width="5"/>']
    for i in range(4):
        a.append(f'<circle cx="555" cy="226" r="108" fill="none" stroke="{[SUN,CREAM][i%2]}" stroke-width="48" stroke-dasharray="169.65 509" transform="rotate({i*90-44} 555 226)"/>')
    for deg in [0,90,180,270]:
        a.append(f'<g transform="rotate({deg} 555 226)">'+line(674,215,684,210,NAVY,4)+line(676,220,687,216,NAVY,4)+'</g>')
    a += ['</g>',path('M0 488L218 430 365 520H0Z',NAVY)]
    return a

SCENES=[('dive','The last dive',plunge),('lane','One length home',lane),('buoy','The night watch',buoy)]

def svg(scene,phase):
    content=''.join(SCENES[scene][2](phase))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{content}</svg>'
