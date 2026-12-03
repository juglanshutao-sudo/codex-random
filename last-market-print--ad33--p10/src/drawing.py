"""Original cut drawing in a 960 × 600 coordinate system.

Each gray specifies the last pull at which a point is still raised.
Coordinates are arranged in the order a drawing would be composed.
"""
from math import sin
from random import Random

from .stories import market_strip

VALUES = ["#ffffff", "#bfbfbf", "#808080", "#404040", "#000000"]


def drawing():
    shapes = []
    put = shapes.append
    rng = Random(29)

    def path(data, ink, outline=None, width=1):
        edge = "" if outline is None else f' stroke="{VALUES[outline]}" stroke-width="{width}"'
        put(f'<path d="{data}" fill="{VALUES[ink]}"{edge}/>')
    def line(data, ink, w):
        put(f'<path d="{data}" fill="none" stroke="{VALUES[ink]}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
    def oval(x,y,rx,ry,k):
        put(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{VALUES[k]}"/>')
    def poly(pts,k):
        path('M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in pts)+' Z',k)
    def hatch_runs(x,y,n,dx,dy,span,rise,k=0,w=1.5):
        for i in range(n):
            q=rng.uniform(-2,2)
            line(f'M{x+i*dx:.1f} {y+i*dy+q:.1f} q{span*.4:.1f} {rise*.25:.1f} {span+rng.uniform(-2,2):.1f} {rise:.1f}',k,w)

    # Warm disk behind the market. Paper cuts through the sun like a cloudbank.
    oval(581,115,53,53,1)
    path('M516 131 Q549 125 578 130 Q603 135 644 123 L655 128 Q608 143 577 138 Q542 134 517 141Z',0)
    path('M516 147 Q558 138 591 147 Q615 153 641 141 L644 146 Q620 160 585 154 Q552 148 522 155Z',0)
    for x,y in [(407,90),(428,84),(447,99),(694,77),(711,75),(817,57)]:
        line(f'M{x-6} {y+2} q3 -5 7 0 q4 -7 10 -6',3,1.8)

    # Distant lane and ridge roofs, kept light around the hands and the fish.
    path('M159 350 L202 317 229 321 270 281 305 290 338 254 362 258 399 219 421 230 440 211 487 247 526 251 546 240 585 260 618 246 659 262 691 234 743 245 780 223 808 230 835 199 912 238 912 393 136 402Z',1)
    for x,y,w,h in [(250,314,57,58),(331,298,58,67),(390,285,54,75),(446,310,50,53),(501,287,54,76),(568,306,48,53),(620,286,60,76)]:
        path(f'M{x-5} {y} l{w*.64} -21 {w*.62} 21 -5 6 -4 -3 0 {h} -{w} 0 0 -{h}Z',2)
        path(f'M{x-6} {y-1} l{w*.59} -23 {w*.72} 22 -9 2 -{w*.56} -15 -{w*.47} 18Z',3)
        for i in range(3):
            path(f'M{x+7+i*(w//3)} {y+14} l7 -1 0 13 -7 2Z',0)
    for x,y in [(277,333),(348,319),(409,312),(464,333),(521,319),(585,330),(639,316)]:
        path(f'M{x} {y} l7 -1 0 23 -7 1Z',3)
        line(f'M{x+2} {y+4} l0 13',1,1)
    # Alley narrows to the distance then fans into wet flagstones.
    path('M17 416 Q238 375 415 362 Q524 354 605 357 Q754 346 943 318 L943 570 22 570Z',1)
    path('M211 474 Q307 421 450 389 Q520 375 577 373 Q471 398 439 411 Q341 443 304 478Z',0)
    path('M34 534 Q206 477 361 445 L402 437 Q250 491 144 542Z',0)
    path('M263 565 Q387 509 556 437 Q624 411 692 401 Q585 438 528 472 L421 536 357 565Z',0)
    path('M502 563 Q638 474 770 447 L934 428 934 457 Q766 460 631 531 L594 563Z',2)
    path('M618 568 Q799 503 935 487 L935 551 849 566Z',3)
    for i in range(104):
        x=rng.uniform(34,921); y=rng.uniform(375,560)
        length=(y-348)*rng.uniform(.08,.35)
        path(f'M{x:.1f} {y:.1f} q{length*.6:.1f} -3 {length:.1f} -2 l-{length*.6:.1f} 3Z',rng.choice([0,0,1,2,3]))

    # Left paper stall: black roof beam, alternating worn canvas, thin awning cords.
    path('M20 105 Q88 98 157 70 Q194 55 222 34 L236 38 Q230 47 229 52 L345 113 359 119 335 131 50 180 20 176Z',4)
    path('M22 108 Q132 94 218 44 L333 112 323 117 45 165 20 162Z',3)
    for i in range(26):
        x=23+i*8; t=i/26
        top=108-59*t*t
        line(f'M{x} {top+4:.1f} q37 15 78 41',1 if i%4==0 else 4,2 if i%4==0 else 3)
    path('M21 165 L341 111 350 118 26 181Z',1)
    path('M22 174 L330 122 331 136 21 197Z',4)
    path('M33 195 L279 146 268 325 30 391Z',3)
    for i in range(9):
        x=40+i*26; y=193-i*5
        path(f'M{x} {y} l15 -3 -5 137 -15 5Z',4)
        line(f'M{x+5} {y+11} q3 35 -2 84',2,1.5)
    # Big tent roof slopes towards the viewer. Catenary hems and three scallops.
    path('M22 247 Q150 215 294 173 L351 225 Q360 232 360 239 Q336 261 313 250 Q297 270 272 261 Q252 281 228 269 Q212 291 186 280 Q151 305 132 292 Q109 312 87 303 Q56 324 21 313Z',4)
    path('M22 244 Q156 213 294 174 L352 230 Q246 249 21 301Z',2)
    for i in range(7):
        x=26+i*39; y=241-i*10
        path(f'M{x} {y} l17 -4 49 53 -23 6Z',1 if i%3==1 else 3)
        line(f'M{x+5} {y+2} q19 21 37 42',0,1.8)
    path('M21 303 Q177 264 353 231 L356 237 Q183 270 21 311Z',1)
    for x,y in [(53,307),(99,297),(146,286),(193,276),(237,265),(279,256),(324,247)]:
        path(f'M{x} {y} l11 -3 -1 7 -4 5 -6 -1Z',2)
    # Stall poles frame the stacks of unsold paper; a folded lattice behind.
    path('M36 315 L47 312 40 469 28 475Z',4)
    path('M299 262 L307 259 303 428 295 432Z',4)
    path('M54 333 L120 314 116 387 47 405Z',1)
    for i in range(6):
        line(f'M{54+i*11} {333-i*3} l-4 67',3,2.5)
    for j in range(3):
        line(f'M53 {340+j*21} l65 -17',3,2.5)
    # A lifting paper sign: a tassel and the single auspicious character 春.
    path('M139 314 L205 297 201 367 135 383Z',4)
    path('M145 318 L199 304 196 363 141 376Z',2)
    for d,w in [('M155 330 l29 -7',3),('M153 337 l33 -8',3),('M150 345 l39 -9',3),('M170 318 q-1 18 -21 36',3.4),('M170 332 q8 10 20 11',3.3),('M158 348 l22 -5 -1 15 -21 6Z',3.3),('M159 355 l18 -4',2.5)]:
        line(d,0,w)
    line('M168 379 l-2 15 m-3 -8 l-2 9 m9 -12 l-1 9',2,2)
    # Low counter and two bundles of woodcuts.
    path('M19 430 L276 377 354 400 348 423 22 492Z',4)
    path('M22 428 L278 380 341 399 36 468 22 465Z',2)
    for x,y,w in [(52,421,95),(101,421,75),(185,395,65)]:
        for i in range(4):
            path(f'M{x} {y-3*i} l{w} -17 29 7 -{w+2} 19Z',0 if i%2 else 3)
        line(f'M{x+w*.53} {y-12} l24 7',2,3)
    path('M29 486 L343 421 331 449 39 514Z',3)
    hatch_runs(51,493,18,15,-3.1,9,-4,1,2)
    path('M42 506 L58 501 47 552 33 551Z M292 457 L307 452 307 486 293 491Z',4)
    # A string over the stall, with two small glowing paper lanterns.
    line('M24 185 Q139 243 284 209 Q400 185 486 129',4,3.3)
    for x,y,s in [(99,223,.86),(226,235,.68)]:
        put(f'<g transform="translate({x},{y}) scale({s})">')
        line('M0 -23 L0 -7',4,2.5)
        path('M-15 -6 Q-28 0 -26 18 Q-24 35 -12 40 L13 39 Q26 32 27 14 Q26 0 15 -6Z',4)
        path('M-12 -4 Q-24 6 -21 20 Q-18 35 -9 37 L12 35 Q22 28 22 13 Q20 2 12 -4Z',2)
        for x1 in (-12,0,11):
            line(f'M{x1*.68} -2 Q{x1*1.48} 15 {x1*.65} 33',1,2.6)
        path('M-13 -10 L13 -10 15 -5 -14 -4Z M-11 37 L12 36 10 43 -9 44Z',4)
        line('M0 43 l0 18 m-3 -8 -2 7 m8 -9 1 8',2,2.2)
        put('</g>')

    # Closed shop opposite. Broad rolling reed blind and corded ring.
    path('M772 82 L938 47 938 392 740 431 734 409Z',4)
    path('M785 107 L928 76 927 326 766 362Z',2)
    for i in range(28):
        y=113+i*8.6
        path(f'M{785-i*.63:.1f} {y:.1f} Q848 {y-21:.1f} 930 {y-32:.1f} l-1 3 Q852 {y-16:.1f} {784-i*.63:.1f} {y+4:.1f}Z',3 if i%4 else 1)
    for x,y in [(800,106),(881,87)]:
        line(f'M{x} {y} q1 112 -8 239',4,4)
        hatch_runs(x-2,y+11,18,-.24,12.5,4,-3,1,1.4)
    path('M762 358 L934 321 933 338 758 377Z',1)
    path('M747 382 L938 342 937 379 743 420Z',3)
    hatch_runs(756,395,19,9,-1.9,6,-5,1,1.7)
    # Overhanging right roof top and toothy eaves.
    path('M721 52 Q797 61 888 33 L940 19 939 76 765 115 719 96 689 62Z',4)
    path('M713 63 Q783 73 899 39 L938 30 936 48 Q826 79 746 88Z',3)
    hatch_runs(752,76,17,10,-2.1,7,-3,1,2)
    path('M746 97 Q811 96 938 60 L938 66 Q814 102 759 105Z',1)
    # Fish suspension rope and curved bamboo hanger. It is being lowered.
    line('M308 128 Q424 114 529 146 Q607 172 678 216 Q725 243 754 246',4,3.8)
    line('M503 140 Q511 165 501 191 M541 152 Q552 167 558 185',3,2.5)
    line('M502 186 Q528 177 557 183',4,3)
    # Huge handmade carp lantern. Its tail fans toward the stall, muzzle meets vendor.
    path('M450 212 Q431 199 408 182 Q378 157 348 161 Q364 184 368 202 Q374 219 389 231 Q366 237 349 264 Q385 270 415 254 L453 235Z',4)
    path('M443 216 Q404 195 363 169 Q387 205 402 222 L423 229 Q394 232 365 257 Q394 256 416 245 L446 232Z',2)
    for d in ['M372 174 Q402 199 432 216','M380 187 Q403 210 429 220','M370 254 Q400 240 428 233','M387 252 l36 -18']:
        line(d,1,2.8)
    path('M468 195 Q474 167 494 153 L503 159 512 148 521 154 533 146 538 154 551 150 564 162 580 166 581 190Z',4)
    path('M476 188 Q490 167 495 164 L503 168 514 157 522 164 533 155 538 163 549 159 569 175Z',2)
    for i in range(6):
        line(f'M{491+i*12} {174-5*sin(i):.1f} l9 10',1,2)
    path('M429 215 Q452 178 503 171 Q560 159 610 178 Q641 187 660 206 Q670 216 672 225 L663 234 Q670 238 665 242 Q651 252 633 252 Q588 283 520 278 Q469 275 435 246 Q425 238 422 233Z',4)
    path('M434 215 Q463 182 507 177 Q561 166 607 184 Q638 195 656 212 Q664 220 665 225 L654 230 649 239 Q610 265 557 269 Q490 276 444 243 L431 232Z',2)
    path('M440 225 Q481 252 548 252 Q612 251 651 229 Q630 258 577 266 Q504 282 448 246Z',1)
    line('M436 221 Q481 182 528 181 Q582 174 620 195',1,3.6)
    # Printed semicircle scale rows. Staggered ribs flatten around the belly.
    for j,(start,y,count) in enumerate([(470,202,6),(453,213,8),(464,225,7),(475,237,5)]):
        for i in range(count):
            x=start+i*16
            curve = (x-520)**2/1050
            line(f'M{x} {y+curve:.1f} q8 11 15 -2',3,2.4)
            line(f'M{x+4} {y+curve+2:.1f} q4 4 7 0',1,1.3)
    # Cheek and eye flank the hand closest to the fish.
    path('M595 182 Q622 199 621 219 Q618 240 593 255 Q612 237 614 219 Q615 198 595 182Z',4)
    line('M603 187 Q637 217 607 245',1,3.1)
    oval(637,211,10.4,11,4); oval(637,209,7,7,0); oval(640,209,3.7,4.4,4)
    path('M651 231 Q659 224 669 223 Q674 224 673 229 Q665 232 656 232Z',1)
    line('M650 238 Q669 231 678 238 Q683 244 680 248',4,2)
    path('M514 246 Q500 264 480 284 Q503 286 528 269 L541 252Z',4)
    path('M518 247 Q509 263 491 278 Q515 271 533 253Z',2)
    line('M498 276 l24 -21',1,2)
    line('M549 275 l-2 16 m-3 0 -5 16 m8 -16 -1 18 m5 -18 4 16',2,2.6)
    path('M540 289 l12 -2 3 6 -16 3Z',4)
    # Stall keeper in profile. Two open sleeves wrap the last print into a roll.
    path('M693 426 Q704 415 734 420 L766 451 Q758 474 756 511 L769 535 759 544 733 540 722 515 720 484 710 477 701 510 685 532 665 529 665 520 681 493Z',4)
    path('M699 442 L728 436 727 466 710 481 702 502 687 518 679 517 690 489Z',3)
    path('M736 451 Q751 459 750 484 L749 507 758 525 743 528 734 509 730 484Z',3)
    hatch_runs(695,465,5,-2,8,7,-7,1,1.8)
    path('M670 521 Q681 529 692 526 L690 535 Q680 541 659 539 Q646 537 651 531Z M737 532 Q751 536 763 530 L776 541 773 548 Q751 549 733 542Z',4)
    line('M652 536 q18 5 34 -2 M737 542 q18 6 35 3',0,2.1)
    # Tied head cloth and the shadow under the jaw.
    path('M703 273 Q712 249 734 252 Q750 253 759 265 Q778 268 774 283 Q771 294 756 294 L752 315 733 327 714 315 711 303 698 292Z',4)
    path('M703 271 Q713 253 735 255 Q748 256 754 265 L744 273 Q728 266 706 282Z',2)
    hatch_runs(705,269,6,6.5,-1,7,-5,1,1.7)
    path('M748 274 Q767 260 770 273 Q773 283 758 286L749 284Z',3)
    line('M756 279 q10 -9 12 -4',1,2)
    path('M710 276 Q721 271 733 274 Q737 279 734 285 L741 287 742 296 734 301 736 311 723 319 710 309 707 300 697 298 701 293 699 289 704 282Z',1)
    path('M712 299 Q723 310 734 299 L734 306 723 316 713 309Z',3)
    path('M701 283 Q708 278 715 280 L711 283 704 284Z',4)
    oval(704,286,1.8,1.6,4)
    line('M701 296 l5 -1 M709 300 l5 -2 M734 291 q4 -5 5 -1',4,1.6)
    # Shoulder, padded coat and ties. The back inclines toward the apron.
    path('M719 306 Q733 304 749 310 Q769 318 773 344 L779 383 790 409 779 425 766 434 763 452 Q738 469 712 463 L683 451 Q674 446 674 435 L687 407 688 374 676 360 650 364 639 352 645 334 665 337 685 334 700 317Z',4)
    path('M721 314 Q741 309 751 319 Q763 325 766 351 L768 382 782 409 765 425 753 445 726 452 685 441 Q701 413 699 382 L695 358 676 352 655 356 649 344 677 343 693 336Z',2)
    path('M746 319 Q751 338 748 354 Q740 365 732 370 L737 384 763 375 760 347Z',3)
    path('M712 320 Q717 329 730 332 L742 315 735 311 726 320 720 312Z',4)
    path('M736 325 Q731 356 720 383 L702 432 694 437 700 410 711 378Z',3)
    line('M731 333 Q728 355 716 383',1,2.6)
    line('M760 380 l-16 6 M765 384 l-15 7 M759 419 l9 -7',1,2.2)
    # Hands close around the end of the cord and the rolled print.
    path('M697 327 Q684 330 674 324 L651 312 639 316 630 330 642 344 668 353 692 349 705 339Z',4)
    path('M697 330 L680 331 654 319 640 328 650 338 673 347 688 345Z',3)
    path('M649 313 L641 309 637 308 634 301 630 299 628 303 630 314 623 309 617 309 620 315 632 324 642 324Z',4)
    path('M643 314 L637 311 631 303 633 316 623 312 633 321 640 320Z',1)
    line('M679 242 Q667 270 641 292 Q624 306 632 314 M635 310 Q624 342 609 353',4,2.3)
    # A red string encircles the scroll. Exposed pale end reads even in silhouette.
    path('M593 346 L666 324 Q675 322 677 331 Q678 336 670 339 L599 361 Q587 362 587 354 Q586 349 593 346Z',4)
    path('M594 348 L666 327 Q672 326 674 331 L598 357Z',0)
    path('M619 339 l4 -1 6 13 -5 1Z M625 338 l2 -1 6 12 -2 1Z',2)
    oval(594,354,6.2,6,3); oval(594,353,3.1,3.2,0); oval(595,353,1.3,1.5,3)
    path('M652 339 Q646 340 640 336 L633 329 635 325 641 330 645 330 642 324 645 322 653 329 660 334Z',4)
    path('M651 336 L644 333 636 328 643 335 648 338Z',1)
    # Dark tied waist apron, interrupted by long diagonal knife strokes.
    path('M696 381 Q728 393 768 376 L773 385 Q735 405 696 392Z',4)
    path('M706 395 Q728 401 747 392 L741 429 733 452 Q712 458 686 446Z',4)
    hatch_runs(712,403,5,6,-1, -9,35,3,2.4)
    line('M747 393 Q762 399 771 411 M748 392 Q766 393 775 403',1,2)
    # Lidded woven basket below the blind, arranged in rising diagonals.
    line('M811 426 Q818 397 838 396 Q859 396 869 418',4,5.5)
    line('M816 422 Q824 400 838 401 Q852 401 862 416',1,2)
    path('M790 425 Q829 410 890 412 L894 423 886 455 Q872 468 816 474 L803 466Z',4)
    path('M799 430 Q842 417 886 419 L880 450 Q852 461 817 465Z',3)
    for i in range(11):
        x=802+i*7.5; y=429-10*sin(i/11*2)
        line(f'M{x:.1f} {y:.1f} l10 24',1,2)
    for i in range(4):
        line(f'M{806+i*1.6} {436+i*6} q41 -4 77 -18',4,2)
    path('M787 424 Q834 408 889 408 L894 414 Q847 414 792 431Z',2)
    # Sharply directed wood-grain flecks on the large colour planes.
    hatch_runs(87,151,7,23,-3.7,10,-2,0,1.2)
    hatch_runs(73,453,9,19,-4,12,-3,1,1.5)
    hatch_runs(800,364,8,13,-2.8,7,-3,0,1.4)
    # Knife pulled across the paving stones; staggered cuts avoid a screen tone.
    for x,y,w in [(97,535,61),(194,493,44),(309,499,87),(362,473,38),(462,450,52),(524,399,32),(517,522,54),(586,480,53),(822,487,47),(863,506,58)]:
        for j in range(3):
            q=rng.uniform(0,7)
            line(f'M{x+q+j*3:.1f} {y+j*2.7:.1f} q{w*.45:.1f} -4 {w-j*9} -6',0 if j!=1 else 3,1.1)
    # The fish carries a second small row of cuts around the gill, like a cloud collar.
    for x,y in [(589,191),(596,197),(599,204),(599,213),(595,222),(590,229)]:
        line(f'M{x} {y} q4 1 5 3',1,1.7)
    # Tiny plum-blossom stencil on the keeper's padded upper sleeve.
    for x,y in [(748,333),(754,348),(745,355)]:
        for a,b in [(0,-2.8),(2.7,-.8),(1.7,2.2),(-1.7,2.2),(-2.7,-.8)]:
            oval(x+a,y+b,1,1.4,1)
    # Artist's cut four-pane seal. Designed as lines and has no font dependency.
    path('M889 516 l28 -2 1 29 -29 2Z',2)
    line('M893 522 l20 -1 M896 526 l4 0 0 10 -5 0 0 -6 M904 525 l8 -1 -1 4 -6 1 0 7 7 -1 M893 540 l19 -2',0,1.65)
    # Hand-trimmed edges maintain an unprinted paper surround on the sheet.
    path('M0 0 H960 V600 H0 Z M22 33 L139 34 240 30 343 32 448 30 557 31 677 30 779 33 852 27 937 24 938 130 935 250 938 360 936 472 936 563 832 565 727 562 622 566 506 563 396 567 284 564 187 566 82 563 21 565 23 474 20 363 22 280 20 180Z',0)
    # The paper border uses an explicit even-odd hollow contour.
    shapes[-1] = shapes[-1].replace('<path ', '<path fill-rule="evenodd" ')
    # A close view above, four moments below. The paper gutters separate time.
    upper = '<g transform="translate(0,-29)">' + ''.join(shapes) + '</g>'
    border = '<path d="M0 0 H960 V19 H0Z M0 338 H960 V600 H0Z" fill="white"/>'
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="960" height="600" viewBox="0 0 960 600">'
            '<rect width="960" height="600" fill="white"/>' + upper + border
            + market_strip(VALUES) + '</svg>')
