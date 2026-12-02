"""The Pleated Hour, a procedural stage performance. All geometry is original."""
import math
from PIL import Image, ImageDraw
import numpy as np

TAU = 2 * math.pi
COLOURS = (
    [(64,22,46),(148,40,55),(233,70,45),(255,162,89)],
    [(23,63,70),(67,125,120),(177,193,148),(255,226,169)],
)


def shade(stops, value):
    value = min(max(value, 0), 0.99999) * (len(stops) - 1)
    i = int(value)
    return tuple(round(a+(b-a)*(value-i)) for a,b in zip(stops[i], stops[i+1]))


def stage(width, height):
    backdrop = Image.new("RGB", (width, height))
    ink = ImageDraw.Draw(backdrop)
    for y in range(height):
        light = (1 - abs(y/height - 0.55)*1.4) * 0.85
        ink.line((0,y,width,y), fill=shade([(18,19,31),(48,45,54)], light))
    # Hanging ruled backdrop and a band of dark floorboards.
    for u in range(9, 100, 6):
        x = round(width*u/100)
        ink.line((x,0,x,round(height*0.83)), fill=(47,43,52))
    for v in (0.837,0.842,0.862,0.91):
        y = round(v*height)
        ink.line((0,y,width,y), fill=(57,50,53))
    return backdrop


def render(backdrop, cues, phase):
    w,h = backdrop.size
    sx = h  # costumes retain their proportions on wide-format stages
    next_cue = min(len(cues)-1, np.searchsorted(cues[:,0],phase,side="right"))
    a,b = cues[next_cue-1], cues[next_cue]
    u = (phase-a[0])/(b[0]-a[0])
    blend = u*u*(3-2*u)
    centre,left,right,turn,bend = a[1:] + (b[1:]-a[1:])*blend
    hip = (w*centre, h*(0.625+0.105*bend))
    lean = (turn-0.5)*0.095
    shoulder = (hip[0]+h*lean,hip[1]-h*(0.17-0.035*bend))
    head = (shoulder[0]+h*lean*0.3, shoulder[1]-h*0.061)
    frame = backdrop.copy()
    d = ImageDraw.Draw(frame)
    d.ellipse((hip[0]-0.115*h,0.845*h,hip[0]+0.14*h,0.857*h),fill=(28,26,35))
    def limb(points, colour, weight):
        d.line(points,fill=colour,width=max(1,round(weight*h)),joint="curve")
    for side in (-1,1):
        foot = (hip[0]+side*h*(0.083+0.092*abs(turn-.5)),h*0.842)
        knee = (hip[0]+side*h*(0.02+0.16*bend),hip[1]+h*0.09)
        colour = (135,103,84) if side==1 else (83,73,75)
        limb([hip,knee,foot,(foot[0]+side*h*.027,foot[1])],colour,.011)
    hands = {}
    def wing(side,lift):
        anchor = (shoulder[0]+side*.041*h,shoulder[1]+.021*h)
        spread = (.67+.33*(turn if side==1 else 1-turn))
        colour = COLOURS[side==1]
        def point(theta, radius):
            ripple = math.sin(4.3*theta-TAU*phase*2+side*.7)
            angle = -0.82-0.87*lift+theta*(2.25+.14*math.sin(TAU*phase))
            angle += 0.14*radius*ripple
            reach = (0.32+0.13*math.sin(math.pi*theta)+0.03*ripple) * radius
            return (anchor[0]+side*sx*spread*reach*math.cos(angle),
                    anchor[1]+sx*reach*math.sin(angle))
        panels = 54
        for i in range(panels):
            q0,q1 = i/panels,(i+1)/panels
            q = (q0+q1)/2
            fold = math.sin(q*TAU*8.5+1.2*math.sin(3*q+TAU*phase*2))
            base = 0.44+.30*fold+.15*math.cos(q*TAU*1.5-TAU*phase)
            for r0,r1,offset in [(0,.32,-.17),(.32,.78,0),(.78,.81,.18),(.81,.97,-.06),(.97,1,.22)]:
                d.polygon([point(q0,r0),point(q1,r0),point(q1,r1),point(q0,r1)],
                          fill=shade(colour,base+offset))
        hands[side] = point(.028,.76)
    wing(-1,left)
    wing(1,right)
    # An opaque bodice, separate profile and two arms locate the fabric in a body.
    skirt = [(shoulder[0]-.030*h,shoulder[1]),(shoulder[0]+.031*h,shoulder[1]),
             (hip[0]+.022*h,hip[1]-.05*h),(hip[0]+.068*h,hip[1]+.028*h),
             (hip[0]-.062*h,hip[1]+.04*h),(hip[0]-.025*h,hip[1]-.05*h)]
    d.polygon(skirt, fill=(46,40,49))
    limb([skirt[0],(hip[0],hip[1]-.04*h),skirt[3]],(199,151,109),.005)
    for side in (-1,1):
        hand = hands[side]
        elbow = (shoulder[0]+side*h*.078,(shoulder[1]+hand[1])/2+.029*h)
        limb([shoulder,elbow,hand],(216,169,126) if side==1 else (146,102,94),.009)
    hx,hy=head
    limb([shoulder,head],(213,167,126),.025)
    d.ellipse((hx-.024*h,hy-.034*h,hx+.024*h,hy+.031*h),fill=(226,186,141))
    d.pieslice((hx-.030*h,hy-.04*h,hx+.027*h,hy+.031*h),150,335,fill=(37,31,43))
    d.ellipse((hx-.034*h,hy-.035*h,hx-.014*h,hy-.015*h),fill=(197,117,78))
    return frame


def create_movie(score, target):
    w,h,n,ms = [score[key] for key in ("width","height","frames","frame_ms")]
    if any(type(v) is not int for v in (w,h,n,ms)):
        raise ValueError("dance dimensions, frames and frame_ms must be integers")
    if not (32<=w<=1600 and 32<=h<=1200 and 2<=n<=900 and 10<=ms<=1000 and ms%10==0):
        raise ValueError("dance requires 32..1600 × 32..1200, 2..900 frames, 10..1000 ms in steps of 10")
    if w*h*n>65_000_000:
        raise ValueError("dance exceeds 65 million pixel-frames")
    cues = np.array(score["cues"], dtype=float)
    if (cues.ndim!=2 or cues.shape[1]!=6 or len(cues)<2 or not np.isfinite(cues).all()
            or (cues<0).any() or (cues>1).any() or not (np.diff(cues[:,0])>0).all()
            or cues[0,0]!=0 or cues[-1,0]!=1 or not np.array_equal(cues[0,1:],cues[-1,1:])):
        raise ValueError("cues need six values in 0..1 per row, ordered phases 0..1 and a closed last pose")
    background = stage(w*2,h*2)
    def paletted_frames():
        for i in range(n):
            pic = render(background,cues,i/n).resize((w,h),Image.Resampling.LANCZOS)
            yield pic.quantize(colors=128, dither=Image.Dither.NONE)
    frames = paletted_frames()
    next(frames).save(target,format="GIF",save_all=True,append_images=frames,
                      loop=0,duration=ms,disposal=1,optimize=False)
