"""Original drawings on a 768 x 432 backlight. Greys are target grain density."""
import re
import numpy as np
from PIL import Image, ImageDraw

W, H = 768, 432
GROUPS = ("seam", "wood", "keeper", "tag", "dust")
COUNTS = (23200, 41000, 22900, 12000, 8400)

class Plate:
    def __init__(self):
        self.image = Image.new("L", (W, H))
        self.draw = ImageDraw.Draw(self.image)
        self.scale, self.dx, self.dy = 1, 0, 0

    def place(self, scale=1, x=0, y=0):
        self.scale, self.dx, self.dy = scale, x, y

    def pt(self, x, y):
        return (round(x*self.scale+self.dx), round(y*self.scale+self.dy))

    def ellipse(self, box, shade=200, outline=None, width=1):
        self.draw.ellipse([self.pt(*box[:2]), self.pt(*box[2:])], shade, outline,
                          max(1, round(width*self.scale)))

    def path(self, commands, shade=200, width=0):
        parts = iter(re.findall(r'[MLCZ]|-?\d+(?:\.\d+)?', commands))
        vertices = []
        closed = False
        for cmd in parts:
            if cmd == 'Z':
                closed = True
            elif cmd in ('M', 'L'):
                vertices.append((float(next(parts)), float(next(parts))))
            elif cmd == 'C':
                a = np.array(vertices[-1])
                b, c, d = np.array([float(next(parts)) for _ in range(6)]).reshape(3,2)
                for t in np.linspace(0, 1, 16)[1:]:
                    vertices.append((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d)
        points = [self.pt(*p) for p in vertices]
        if width:
            self.draw.line(points + ([points[0]] if closed else []), shade,
                           max(1, round(self.scale*width)), joint="curve")
        else:
            self.draw.polygon(points, shade)

def tag(p, x, y, size, ring=True):
    """The recurring room fob, drawn by hand including the cutout numerals."""
    p.place(size, x, y)
    if ring:
        p.ellipse((-15,-41,16,7), None, 200, 5)
    p.path('M -29 9 L -16 -4 L 15 -4 L 31 9 L 31 62 L 0 83 L -30 63 Z', 235)
    p.path('M -25 12 L -13 1 L 13 1 L 25 12 L 25 58 L 0 75 L -24 60 Z', 62, 2)
    p.ellipse((-4,1,4,9), 0)
    p.ellipse((-19,24,-1,51), 0)
    p.ellipse((-14,29,-6,46), 220)
    p.path('M 3 26 L 20 26 L 9 51', 0, 5)
    p.path('M -8 61 L 8 61', 20, 2)
    p.place()

def folds(p, tidy):
    # Three dark folds survive as the three tooth lands in the close-up.
    for i in range(3):
        shift = i*45
        p.place(1, shift, 0)
        if tidy:
            p.path('M 226 236 C 279 231 322 235 358 245 C 329 243 281 243 244 245 Z', 230-i*24)
        else:
            p.path('M 211 242 C 247 204 264 203 284 218 C 312 236 339 231 359 223 C 334 250 303 244 279 231 C 260 221 242 231 211 242 Z', 230-i*24)
    p.place()

def room(p, g, tidy):
    if g == 'seam':
        folds(p, tidy)
    if g == 'wood':
        # Arched spindle headboard, foot rail, pillow and tuck.
        p.path('M 95 302 L 95 178 C 112 141 135 131 156 132 C 180 134 195 145 206 166 L 206 236 L 195 243 L 193 172 C 169 133 127 137 107 179 L 107 299 Z', 225)
        for x,top in [(121,163),(138,153),(156,150),(173,154),(189,165)]:
            p.path(f'M {x} {top} L {x+1} 237', 115, 3)
        p.path('M 103 231 C 135 207 168 190 202 190 C 224 190 244 198 262 207 L 226 236 L 157 247 Z', 163)
        p.path('M 116 229 C 143 207 190 193 204 196 C 227 197 236 201 249 207 C 221 206 183 218 162 230 Z', 10)
        p.path('M 100 239 C 140 224 212 224 267 225 C 353 227 425 213 474 225 L 522 253 L 528 279 C 411 270 296 284 200 287 L 112 278 Z', 134)
        p.path('M 113 246 C 188 228 249 240 306 236 C 368 235 426 224 470 232 L 505 249 C 387 241 240 274 110 262 Z', 8)
        p.path('M 110 282 C 228 302 414 268 524 281 L 527 290 C 381 285 239 314 110 292 Z', 233)
        for x,y in [(104,268),(199,287),(517,265)]:
            p.path(f'M {x} {y} L {x+9} {y+1} L {x+5} {y+51} L {x} {y+53} Z', 222)
        p.path('M 501 275 L 498 240 C 497 234 505 232 508 240 L 511 270 L 524 271 L 522 224 C 523 217 531 217 532 224 L 533 283 Z',236)
    if g == 'keeper':
        # Bent head, hair knot and nose in profile, tied apron and reaching fingers.
        p.place(1, (-14 if tidy else 0), (4 if tidy else 0))
        p.ellipse((566,115,595,145), 232)
        p.path('M 533 115 C 548 89 577 101 579 121 C 578 136 569 146 560 152 L 566 163 L 548 177 L 538 155 L 525 153 L 523 144 L 516 140 L 522 133 C 520 123 526 118 533 115 Z', 235)
        p.path('M 523 128 C 533 118 538 117 546 116 C 542 125 531 126 523 130 Z', 0)
        p.path('M 555 146 C 568 141 586 148 596 165 C 615 194 622 228 639 255 L 628 268 L 645 294 C 621 307 581 309 554 299 L 556 247 L 544 212 L 529 185 Z', 220)
        p.path('M 550 161 L 561 170 L 581 215 L 593 248 L 611 292 C 590 300 573 298 562 295 L 564 240 L 548 207 Z', 44)
        p.path('M 556 185 C 562 192 559 203 550 209 L 519 225 L 481 233 L 469 233 L 464 230 L 482 223 L 510 216 L 542 190 Z', 218)
        p.path('M 545 179 C 545 187 540 192 532 195 L 506 206 L 475 209 L 467 216 L 450 217 L 458 209 L 468 204 L 501 198 L 534 177 Z', 207)
        p.path('M 560 301 L 575 302 L 568 339 L 571 343 L 551 343 L 554 338 Z', 225)
        p.path('M 607 306 L 622 301 L 635 330 L 644 335 L 624 339 L 619 333 Z', 225)
        p.place()
    if g == 'tag':
        # Lamp and its pool later become the close-up fob.
        p.path('M 48 187 L 57 153 L 80 153 L 94 187 Z', 177)
        p.path('M 66 190 L 72 190 L 72 219 L 88 225 L 49 225 L 66 218 Z', 237)
        p.path('M 41 228 L 98 228 L 95 235 L 48 237 L 49 280 L 45 282 Z', 160)
    if g == 'dust':
        p.path('M 62 350 C 239 327 386 319 489 331 C 384 328 232 348 111 360 Z', 56)
        p.path('M 648 81 L 711 81 L 713 173 L 649 173 Z', 87, 4)
        p.path('M 679 83 L 679 171 M 679 171', 68, 3)
        p.path('M 650 128 L 709 127', 73, 3)
        p.ellipse((684,92,702,110), 140)
        p.ellipse((690,89,706,105), 0)
        p.path('M 116 350 C 227 335 450 326 617 319',55,2)

def closeup(p, g):
    if g == 'seam':
        p.path('M 303 179 L 641 178 L 653 189 L 650 200 L 621 200 L 621 235 L 605 235 L 602 216 L 586 215 L 584 249 L 565 249 L 562 224 L 546 225 L 544 237 L 526 237 L 525 202 L 304 202 Z', 231)
        p.path('M 332 185 C 409 183 538 187 630 183', 8, 3)
    if g == 'wood':
        p.ellipse((157,118,321,260), 203)
        p.ellipse((177,136,296,240), 1)
        p.ellipse((189,146,288,228), 162)
        p.ellipse((205,160,271,217), 0)
        p.path('M 289 165 L 326 168 L 337 178 L 337 203 L 317 212 L 289 211 Z', 231)
        p.path('M 308 170 L 308 208 M 308 208', 20, 4)
    if g == 'keeper':
        # Linen sleeve and fingertips that gently pinch the key ring from above.
        p.path('M 71 20 C 113 24 139 35 162 48 L 207 66 C 228 73 242 87 246 105 L 245 125 L 239 128 L 233 113 L 224 101 L 216 98 C 226 117 223 133 216 143 L 210 145 L 207 137 L 211 118 L 198 101 L 174 99 L 145 85 L 107 69 L 67 60 Z', 171)
        p.path('M 162 48 C 152 55 143 70 143 81', 15, 4)
        p.path('M 189 70 C 209 76 220 84 227 94', 11, 3)
    if g == 'tag':
        tag(p, 188, 286, .88)
    if g == 'dust':
        p.path('M 100 316 C 230 258 439 250 605 266 C 454 258 262 275 124 329 Z',85)
        p.path('M 254 289 C 370 271 542 268 646 277',70,3)
        p.path('M 443 305 C 500 289 612 286 681 292',50,2)

def on_stairs(p, g, lower):
    if g == 'seam':
        edge=[(73,125),(152,125)]
        for i in range(9):
            x,y=edge[-1]
            edge.extend([(x,y+23),(x+53,y+23)])
        edge.extend([(691,332),(691,344),(620,344),(121,143),(73,143)])
        p.path('M '+' L '.join(f'{x} {y}' for x,y in edge)+' Z',230)
        for i in range(9):
            x,y=152+i*53,148+i*23
            p.path(f'M {x+2} {y+5} L {x+32} {y+5} L {x+32} {y+8} Z',60)
    if g == 'wood':
        p.path('M 88 72 L 104 73 L 606 284 L 635 285 L 637 290 L 601 292 L 98 82 L 88 81 Z',230)
        for i in range(9):
            x,y=109+i*54,83+i*22.6
            p.path(f'M {x} {y} L {x+5} {y+2} L {x+5} {y+44} L {x+1} {y+42} Z',171)
        p.path('M 75 149 L 622 364 L 700 366 L 697 372 L 613 372 L 73 159 Z',170)
        p.path('M 63 322 L 65 166 L 85 174 L 84 320 Z',102)
        p.path('M 126 309 L 128 188 L 144 198 L 144 303 Z',68)
        p.path('M 578 336 L 592 342 L 590 372 L 583 372 Z',160)
    if g == 'keeper':
        x,y=(400,253) if lower else (295,207)
        p.place(.78,x,y)
        p.ellipse((-12,-108,6,-89),230)
        p.path('M -5 -98 C -5 -119 22 -117 25 -101 L 25 -95 L 30 -89 L 24 -87 L 23 -81 L 13 -80 L 14 -74 L -1 -73 L 1 -85 Z',235)
        p.path('M 0 -80 C 13 -82 23 -72 24 -61 L 30 -38 L 24 -23 L 31 -7 L -17 -7 L -14 -38 L -15 -60 Z',227)
        p.path('M 10 -75 L 15 -70 L 21 -54 L 16 -48 L 27 -13 L 10 -14 L 3 -45 Z',43)
        p.path('M 19 -65 L 27 -49 L 43 -46 L 46 -42 L 22 -42 L 12 -59 Z',239)
        p.path('M -15 -9 L 3 -9 L 0 1 L -11 14 L -4 17 L -24 17 L -24 12 L -15 -1 Z',210)
        p.path('M 12 -9 L 26 -9 L 34 9 L 41 12 L 42 16 L 27 16 L 24 11 Z',223)
        p.place()
    if g == 'tag':
        x,y=(437,228) if lower else (332,182)
        tag(p,x,y,.26)
    if g == 'dust':
        p.path('M 511 55 L 625 55 L 625 163 L 511 163 Z',100,5)
        p.path('M 566 56 L 566 161',95,4)
        p.path('M 512 110 L 622 109',85,3)
        p.path('M 471 217 L 679 143 L 672 153 L 483 221 Z',37)
        p.path('M 305 355 C 426 342 566 359 708 376',55,3)

RACK_TAG={'offer':(374,216),'above':(489,166),'hung':(489,203),
          'open':(489,203),'leave':(489,203),'day':(489,203)}

def counter(p, g, stage):
    if g == 'tag':
        x,y=RACK_TAG[stage]
        tag(p,x,y,.87,ring=False)
        # Braided cord converges at a single eye. Its apex clears the lip of the
        # hook on approach, then settles in the bowl as the fingers loosen.
        p.place(1,x,y)
        p.path('M -1 4 C -12 -17 -21 -34 -12 -53 C -8 -62 1 -63 8 -55 C 20 -42 10 -18 2 3',221,3)
        p.ellipse((-3,0,4,7),205)
        p.place()
    if g == 'wood':
        # An open wall rail: the air behind each full J is bare lit glass.
        p.path('M 418 73 L 670 70 L 692 75 L 689 98 L 419 101 L 407 96 L 408 78 Z',123)
        p.path('M 409 94 C 492 96 616 91 688 92 L 689 99 L 419 103 Z',201)
        p.path('M 425 82 C 471 78 510 82 548 78 M 548 78',16,2)
        p.path('M 578 86 C 614 82 648 84 671 82',20,2)
        for x in (474,557,640):
            p.ellipse((x-7,82,x+7,96),230)
            p.ellipse((x-2,85,x+2,89),15)
            p.path(f'M {x} 91 L {x} 126 C {x} 153 {x+22} 155 {x+25} 130 L {x+26} 119',239,7)
            p.ellipse((x+22,116,x+29,123),227)
        p.path('M 392 319 C 499 312 596 306 712 310 L 717 321 L 406 335 L 385 329 Z',197)
        p.path('M 413 335 L 425 334 L 424 366 L 417 369 Z',190)
        p.path('M 688 324 L 704 325 L 703 361 L 692 364 Z',198)
        # Old counter bell.
        p.path('M 600 302 C 602 287 612 282 622 281 L 624 276 L 632 276 L 634 281 C 645 283 655 288 657 301 Z',211)
        p.path('M 596 304 L 661 303 L 663 308 L 594 310 Z',232)
    if g == 'keeper':
        if stage in ('offer','above','hung','open'):
            x,y={'offer':(0,0),'above':(115,-50),'hung':(115,-13),'open':(67,-5)}[stage]
            p.place(1,x,y)
            if stage=='open':
                p.path('M -122 294 C -20 285 93 245 187 214 L 229 197 L 282 184 L 329 157 L 357 140 C 367 134 375 134 378 138 L 379 142 L 358 153 L 345 166 L 366 160 L 390 156 L 395 160 L 391 164 L 371 168 L 344 183 L 359 186 L 375 186 L 376 191 L 367 194 L 345 194 L 324 190 C 307 204 282 216 255 219 L 231 228 C 133 282 44 327 -85 359 Z',210)
            else:
                p.path('M -122 294 C -22 282 71 261 181 222 L 224 205 L 257 194 C 284 183 305 177 323 168 L 346 154 C 355 148 363 147 373 149 L 379 151 C 385 153 381 158 375 159 L 359 159 L 344 171 C 357 166 365 165 372 166 C 379 169 375 172 370 174 L 353 181 L 336 192 C 319 208 294 218 265 221 L 232 227 C 139 280 66 317 -85 359 Z',210)
            p.path('M 189 218 L 214 209 L 235 230 L 216 240 Z',15)
            p.path('M 336 184 C 343 182 350 179 356 175',8,3)
            p.path('M 20 286 C 80 270 129 253 172 239',50,3)
        else:
            p.path('M -9 256 C 42 252 77 240 112 239 C 127 240 142 247 154 257 L 161 267 L 158 271 L 144 262 L 138 259 L 149 272 L 146 277 L 128 265 L 118 264 L 131 274 L 125 279 L 110 272 C 80 278 45 299 -7 307 Z' if stage=='leave' else 'M 11 72 L 35 68 C 65 103 55 174 35 209 C 37 226 45 246 57 267 L 19 285 L 9 281 Z',179)
        p.place()
    if g == 'seam':
        # The risers open into two ribbons. The gap between them receives dawn.
        level={'offer':210,'above':202,'hung':198,'open':193,'leave':182,'day':169}[stage]
        p.path(f'M 52 {level+17} C 103 {level+5} 157 {level-4} 210 {level-2} C 241 {level} 263 {level+5} 294 {level+1} L 309 {level+6} C 220 {level+18} 143 {level+6} 53 {level+23} Z',190)
        p.path(f'M 52 {level+32} C 145 {level+9} 221 {level+22} 311 {level+12} L 314 {level+18} C 249 {level+31} 147 {level+24} 52 {level+39} Z',139)
        p.path('M 45 66 L 57 66 L 59 280 L 45 287 Z',160)
        p.path('M 307 65 L 319 63 L 320 269 L 308 277 Z',155)
        p.path('M 45 65 L 317 62 L 320 69 L 51 74 Z',149)
        p.path('M 46 283 L 321 264 L 325 272 L 45 292 Z',192)
    if g == 'dust':
        p.path('M 319 274 L 367 308 L 383 309 L 325 270 Z',73)
        p.path('M 57 289 C 135 304 230 321 313 351 C 206 325 119 310 42 300 Z',55)
        p.path('M 407 378 C 500 360 646 353 715 363',65,3)
        p.path('M 575 80 C 591 78 621 76 638 78',40,2)
        if stage in ('leave','day'):
            # A distant chimney, then two swifts. They emerge as the sleeve recedes.
            horizon = 169 if stage == 'day' else 182
            p.path(f'M 64 {horizon+12} L 77 {horizon+7} L 80 {horizon+1} L 83 {horizon} L 84 {horizon+6} L 95 {horizon+5} L 107 {horizon+10} Z',102)
            if stage == 'day':
                p.path('M 202 128 C 206 127 211 130 214 134 C 216 129 223 125 229 126 C 224 128 218 132 215 137 C 211 134 206 129 202 128 Z',107)
                p.path('M 230 119 C 235 118 238 121 240 123 C 244 118 248 117 253 118 C 249 119 245 122 241 126 Z',78)


SCENES = ('bed','tidy','key','upper','lower','offer','above','hung','open','leave','day')
def mask(scene, group):
    p=Plate()
    if scene in ('bed','tidy'):
        room(p,group,scene=='tidy')
    elif scene=='key':
        closeup(p,group)
    elif scene in ('upper','lower'):
        on_stairs(p,group,scene=='lower')
    else:
        counter(p,group,scene)
    return np.asarray(p.image)
