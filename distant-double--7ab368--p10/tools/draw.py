"""Original, deterministic vector plates. Coordinates in common 640 x 480 frame."""
from pathlib import Path
import math, random
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'sources'
def p(d, fill='none', width=2, stroke='#222'):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
def ell(x,y,rx,ry,fill='none',w=2):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="#222" stroke-width="{w}"/>'
def write(name, body):
    (OUT/f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="480" viewBox="0 0 640 480"><rect width="640" height="480" fill="white"/>{body}</svg>')
def moth():
    # Left forewing and hindwing. Veins terminate on scallops in the silhouette.
    upper='M313 235 Q260 178 176 132 Q122 101 73 89 Q51 84 59 108 Q67 165 121 230 Q161 277 227 273 Q277 273 313 248Z'
    lower='M305 241 Q249 231 174 249 Q131 260 140 290 Q143 318 161 324 Q165 349 190 341 Q203 363 220 349 Q228 368 246 348 Q267 355 275 331 Q295 318 312 261Z'
    side=p(lower,'#eee',5)+p(upper,'#f7f7f7',5)
    for x,y in [(61,100),(76,143),(87,172),(111,205),(134,238),(165,258),(212,271)]:
        side+=p(f'M310 238 Q{(x+305)/2} {y-8} {x} {y}',width=3)
    for x,y in [(145,290),(163,322),(191,338),(218,347),(245,344),(272,325)]:
        side+=p(f'M303 249 Q255 273 {x} {y}',width=2.7)
    # The engraved bands follow the wing margin, with many separated strokes.
    clip=f'<defs><clipPath id="wing"><path d="{upper}"/></clipPath><clipPath id="hind"><path d="{lower}"/></clipPath></defs>'
    side+='<g clip-path="url(#wing)">'
    for i in range(34):
        x=45+i*2.1
        side+=p(f'M{x} 83 Q{x+17} 180 {x+114} 252 Q{x+121} 260 {x+150} 281',width=1.1 if i%4 else 3)
    side+='</g><g clip-path="url(#hind)">'
    for i in range(35):
        side+=p(f'M{127+i*2.3} 239 Q{117+i*2.5} 351 {218+i*3} 357',width=1.5)
    side+='</g>'
    side+=p('M213 196 Q232 175 256 205 Q235 225 213 196Z','#333',2)+ell(235,198,8,8,'white',1)+ell(236,198,4,5,'#333',1)
    side+=ell(207,297,15,20,'#444',2)+ell(207,296,8,12,'white',1)+ell(207,296,4,6,'#333',1)
    side+=p('M316 213 Q298 166 265 150',width=3)
    for i in range(14):
        t=i/14
        x=268+46*t;y=151+57*t**1.6
        side+=p(f'M{x} {y} l-9 -13 m9 13 l-11 -2',width=1.7)
    body=ell(320,232,12,21,'#666',3)+p('M310 244 Q307 286 320 316 Q333 286 330 244Z','#777',3)+ell(320,210,9,10,'#333',2)
    for i in range(10):body+=p(f'M313 {247+5*i} q8 6 14 0',stroke='#eee',width=2)
    return clip+side+'<g transform="translate(640 0) scale(-1 1)">'+side+'</g>'+body
def hourglass():
    return p('M216 86 H424 V109 H408 Q411 178 339 225 Q316 240 339 255 Q412 306 409 376 H425 V399 H215 V376 H231 Q228 305 301 255 Q323 239 301 225 Q231 179 230 109 H216Z','#262626',2)+p('M252 113 H388 Q390 170 322 215 Q251 168 252 113Z','white',0)+p('M323 263 Q384 302 389 363 L323 318 L251 363 Q257 304 323 263Z','white',0)+p('M261 148 H380 Q367 176 322 204 Q284 183 261 148Z','#555',0)
def jelly():
    dome='M146 240 C135 178 181 91 259 72 C351 44 443 90 478 159 Q501 202 495 242 Q479 227 466 247 Q450 228 433 251 Q415 229 399 251 Q380 231 363 252 Q344 231 324 253 Q306 230 288 252 Q270 229 251 250 Q234 227 215 248 Q198 224 179 247 Q164 227 146 240Z'
    s='<defs><clipPath id="bell"><path d="'+dome+'"/></clipPath></defs>'
    for i in range(31):
        x=153+11*i
        length=102+49*math.sin(i*7.21)**2+22*math.sin(i*.12)
        amp=11+8*math.sin(i*3.1)
        d=f'M{x} 230'
        for j in range(1,45):
            t=j/44
            d+=f'L{x+amp*math.sin(t*9+i*.4)*t+18*t*t:.1f} {230+t*length:.1f}'
        s+=p(d,width=3 if i%4==0 else 1.5)
    for i in range(5):
        d=f'M{245+33*i} 230'
        for j in range(1,66):
            t=j/65; d+=f'L{245+33*i+14*math.sin(t*20+i)*t+8*math.sin(t*64+i):.1f} {230+t*(135+12*i):.1f}'
        s+=p(d,width=5)
    s+=p(dome,'#eee',5)+'<g clip-path="url(#bell)">'
    for i in range(30):
        x=129+i*13
        s+=p(f'M320 66 Q{x} 77 {x} 248',width=1.5 if i%4 else 3)
    for i in range(10):
        s+=p(f'M125 {205+i*4} Q320 {235+i*3} 509 {205+i*4}',width=1.5)
    rng=random.Random(26)
    for i in range(420):
        x=rng.uniform(148,492);y=rng.uniform(72,221)
        s+=p(f'M{x:.1f} {y:.1f} l2 -2',width=1.5)
    return s+'</g>'
def bulb():
    return p('M320 64 C242 64 201 115 201 177 C201 245 259 264 270 312 L275 331 H366 L371 313 C381 269 439 243 439 177 C439 110 390 64 320 64Z','#333',0)+p('M320 89 C259 89 227 127 227 180 C227 234 279 260 291 302 H350 C363 258 413 233 413 180 C413 123 376 89 320 89Z','white',0)+p('M273 342 H367 L365 367 H275Z M282 378 H359 Q355 405 320 407 Q288 406 282 378Z','#222',0)+p('M305 304 L294 223 L320 241 L346 221 L334 304',width=10)
def fish():
    s=p('M188 230 Q143 207 88 172 Q86 210 113 241 Q94 265 82 310 Q140 290 191 262Z','#eee',4)
    for i in range(15):
        t=i/14;x=87+22*math.sin(t*math.pi);y=175+t*131
        s+=p(f'M184 247 Q145 {224+t*49} {x} {y}',width=1.6)
    s+=p('M244 182 Q268 158 283 120 Q318 131 352 113 Q381 133 423 173 L423 191Z','#ddd',4)
    for i in range(19):s+=p(f'M{250+i*8} 182 Q{268+i*6} 163 {281+i*5} {127-9*math.sin(i/6)}',width=2)
    s+=p('M271 288 Q273 324 317 350 Q318 317 338 296Z M362 300 Q387 327 406 331 L410 293Z','#eee',4)
    body='M165 243 Q204 214 227 196 Q293 149 383 164 Q472 166 535 225 Q567 247 550 252 L537 255 L549 260 Q487 321 390 324 Q296 334 224 280 Q201 263 165 264Z'
    s+=p(body,'#f4f4f4',4)+'<defs><clipPath id="sc"><path d="'+body+'"/></clipPath></defs><g clip-path="url(#sc)">'
    for j in range(14):
        y=156+j*14
        for i in range(19):
            x=173+i*14+(j%2)*7
            if x>423-12*math.cos(j/4):continue
            s+=p(f'M{x} {y} q12 7 0 16',width=1.6)
    s+='</g>'+p('M430 175 Q398 211 429 252 Q443 275 418 309 M437 212 Q422 249 448 264',width=3.5)
    s+=ell(487,215,14,13,'#eee',3)+ell(489,215,8,8,'#222',2)+ell(491,212,2,2,'white',0)
    s+=p('M431 254 Q390 241 360 255 Q360 286 348 301 Q405 302 431 254Z','#eee',3)
    for i in range(11):s+=p(f'M426 255 Q397 {252+i*4} {362-i} {255+i*4}',width=1.3)
    s+=p('M548 251 Q533 254 521 249 M529 261 Q524 268 507 274',width=2.5)
    return s
def boat():
    return p('M305 73 H321 V331 H305Z M288 94 L288 298 H131Z M341 140 Q418 197 468 296 H340Z M99 318 Q294 333 530 313 L470 375 Q329 393 184 378Z','#222',0)
if __name__=='__main__':
    for name,f in [('moth',moth),('hourglass',hourglass),('jelly',jelly),('bulb',bulb),('fish',fish),('boat',boat)]:write(name,f())
