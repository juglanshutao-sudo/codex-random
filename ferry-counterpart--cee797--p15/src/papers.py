"""Draw two original colour woodcut papers at 254 ppi."""
from PIL import Image,ImageDraw
from scene import *
from light import registered_light
import random
S=10
WARM=[(242,187,126),(250,208,149),(234,164,116),(198,113,81),(232,160,99),(249,202,132),(233,148,98)]
COOL=[(30,47,74),(47,78,96),(71,111,124),(57,89,92),(32,83,99),(46,103,112),(22,64,85)]
def material(name):
    warm=name=='A'; seed=2747 if warm else 7113
    rng=random.Random(seed);gen=np.random.default_rng(seed)
    w,h=W*S,H*S
    yy,xx=np.mgrid[:h,:w].astype('float32')/S
    levels=[0,35,57,84,102,145,178];color=np.array(WARM if warm else COOL)
    glow=3*np.sin(xx/(17 if warm else 8)+yy/38)+3*np.cos(xx/9-yy/21)
    grain=gen.normal(0,2.7,(h,w))+glow
    field=Image.fromarray(gen.integers(0,255,(56,47),dtype='uint8')).resize((w,h),Image.Resampling.BICUBIC)
    grain+=(np.array(field).astype(float)-128)*.04
    rgb=np.stack([np.interp(yy,levels,color[:,i])+grain for i in range(3)],axis=-1)
    im=Image.fromarray(np.clip(rgb,0,255).astype('uint8')); d=ImageDraw.Draw(im)
    ink=(122,62,49) if warm else (15,49,69)
    milk=(255,222,164) if warm else (135,174,168)
    pale=(243,193,131) if warm else (88,135,139)
    deep=(153,82,59) if warm else (26,61,76)
    def line(ps,c,th=.17):
        d.line([(round(x*S),round(y*S)) for x,y in ps],fill=c,width=max(1,round(th*S)),joint='curve')
    def path(cmd,c,w):line(points(cmd),c,w)
    def shape(ps,c):d.polygon([(round(x*S),round(y*S)) for x,y in ps],fill=c)
    def ellipse(x,y,rx,ry,c):d.ellipse(tuple(round(v*S) for v in (x-rx,y-ry,x+rx,y+ry)),fill=c)
    # Interleaved tapered cuts create grain, deliberately finer in the sky.
    for n in range(2450):
        x=rng.uniform(-4,W);y=rng.uniform(0,H);l=rng.triangular(.3,6,1.2)
        sl=rng.uniform(-.22,.22)+(.12 if warm else -.09)
        line([(x,y),(x+l*.62,y+sl*.75),(x+l,y+sl)],rng.choice([pale,pale,deep]),.075)
    # Drifting engraved cloud banks with asymmetric tips and layered shoulders.
    for x,y,l,hh in ([(-12,15,48,3),(54,13,44,2.3),(98,37,72,4),(3,46,27,1.4),(59,40,24,1.5)] if warm else
                        [(-12,26,45,3),(64,17,67,3.3),(104,41,60,3),(21,44,37,1.9),(76,31,25,1.15)]):
        for row in range(8):
            off=row/7; start=off*.13+.018*rng.random();stop=1-off*.19
            ps=[]
            for t in np.linspace(start,stop,125):
                upper=(np.sin(np.pi*t)**2)*(.37+.63*(np.cos(10*t-.8)**2))
                ps.append((x+l*t,y-hh*upper*(1-off)+row*.26+.15*np.sin(21*t)))
            line(ps,milk if row%3 else deep,.18 if row%3 else .12)
    # Crags, each cut tapers along one shoulder rather than filling a band.
    for cx,cy,rad,reach in [(16,57,16,16),(45,45,25,26),(84,53,17,16),(121,45,21,28),(151,48,13,19)]:
        for j in range(38):
            xx0=cx+rng.uniform(-rad,rad);dist=abs(xx0-cx)/rad
            y0=cy+dist*reach*.55+rng.uniform(1,reach*.85)
            length=rng.uniform(1,7)*(1-.4*dist)
            sign=-1 if xx0<cx else 1
            ps=[(xx0,y0),(xx0+sign*.4*length,y0+length*.47),(xx0+sign*.48*length,y0+length*.66),(xx0+sign*length,y0+length)]
            line(ps,rng.choice([ink,pale,milk]),rng.choice([.13,.18,.22]))
    # Lines of mud and reeds gather on the land shelf, with hand-cut buildings.
    for _ in range(200):
        x=rng.uniform(-1,153); y=rng.uniform(83,94)
        a=rng.uniform(.5,5);line([(x,y),(x+a*.5,y-.18),(x+a,y-.1)],rng.choice([deep,pale,milk]),.16)
    for x,y,sc in [(96.6,68.4,.65),(132.5,64.7,.85)]:
        def xy(a,b):return (x+a*sc,y+b*sc)
        shape([xy(-12,7),xy(1,-1.3),xy(11,3),xy(13,2),xy(10,5),xy(-8,9),xy(-13,9)],ink)
        shape([xy(-7,8.8),xy(9,5.7),xy(9,12),xy(-7,15)],milk)
        for j in [-5,-1,3,7]:
            a,b=xy(j,8.5-(j+5)*.18);line([(a,b),(a,b+4.7*sc)],ink,.45)
        line([xy(-10,15.8),xy(12,11.8)],ink,.6)
    for _ in range(52):
        x=rng.uniform(54,152);y=rng.uniform(79,91)
        l=rng.uniform(.7,2.3);line([(x,y),(x+.3,y-l),(x+.7,y-.8*l)],deep,.25)
    # A flowing spectrum of long wave crests and paired shorter chiselled troughs.
    for row in range(89):
        y=94+row*1.0
        x=rng.uniform(-22,0)
        while x<155:
            length=rng.uniform(2.5,17)*(1+(y-94)/120);ampl=rng.uniform(.13,.57)
            def wave(t):
                return y+ampl*(np.sin((x+t)/7+y*.31)+.4*np.sin((x+t)/3.3-y*.2))+1.05*np.sin((x+t)/(17 if warm else 23)+y*(.093 if warm else -.077))
            ps=[(x+t,wave(t)) for t in np.linspace(0,length,25)]
            color=rng.choices([deep,pale,milk,ink],[4,4,1,1])[0]
            line(ps,color,rng.choice([.14,.18,.24,.32]))
            if length>13 and rng.random()<.17:
                pts=ps+[(a,b+.35*np.sin(k*math.pi/24)) for k,(a,b) in reversed(list(enumerate(ps)))]
                shape(pts,color)
            x+=length+rng.uniform(1,7)
    # Two registered light paths strike the water at different coordinates.
    for _ in range(147):
        y=rng.uniform(97,172);spread=(y-85)*.21
        mid=(42 if warm else 41.5)+3*np.sin(y/7)
        x=rng.gauss(mid,spread*.55);l=rng.uniform(.6,4.2)*(1+(y-95)/130)
        line([(x-l/2,y+.12),(x,y),(x+l/2,y+.1)],milk,rng.uniform(.11,.37))
    # Ferry-specific engravings sit in the material, registered to the cut shell.
    for x in [47.3,52,59,66,73,80,85.5,89]:
        t=(x-66)/24;y=109.6+5*t*t
        path(f'M {x} {y} Q {x-1.3} {y+2} {x-2.3} {y+5.1}',deep,.35)
    for j in range(4):
        path(f'M {26+j*1.4} {127+j*1.8} Q 43 {135+j*.9} 65 {132+j*1.45} Q 92 {131+j*1.4} {114-j*2} {123+j*2}',deep if j%2 else milk,.34)
    # Figure, conical hat, bent arms and the sweep oar are ink on the two papers.
    x,y=102,118
    shape([(99.1,116.7),(100.4,111.2),(102.4,110.1),(104.5,111.4),(106.7,116.6),(105.7,117.3),(103.3,114),(104.4,119.3),(100.6,120.1)],ink)
    line([(101.3,117.9),(99.6,120.8),(97.9,121.7)],ink,.84)
    line([(103.2,118.2),(105.6,120.2),(108,119.6)],ink,.85)
    ellipse(102.7,109.3,1.15,1.45,ink)
    shape([(99.8,109.3),(102.2,106.8),(105.7,108.3),(103.3,109.4)],ink)
    line([(103.2,111.9),(104.8,114.1),(106.2,112.3)],ink,.67)
    line([(103.4,107.4),(121.4,139.1)],ink,.35)
    shape([(118.6,133.6),(119.5,133.9),(122.4,138.8),(121.4,140),(120.7,139.3)],ink)
    # Broken dark ribbons under the hull record the counter-current.
    for j in range(23):
        y=139.2+j*.43;span=36*(1-j/29)
        cx=68+3.4*np.sin(j*.8)-j*.2
        xx0=cx-span
        while xx0<cx+span:
            le=min(rng.uniform(2.5,12),cx+span-xx0)
            if le<.7:break
            ps=[(xx0+t,y+.28*np.sin((xx0+t)/3.2+y)) for t in np.linspace(0,le,12)]
            ps+= [(a,b+.31*np.sin(k*math.pi/11)) for k,(a,b) in reversed(list(enumerate(ps)))]
            shape(ps,deep if j%4 else ink)
            xx0+=le+rng.uniform(.8,4.4)
    for x,y,size in [(78,32,1.55),(85,29,1.15),(90,32.5,.85)]:
        line([(x-2*size,y-.5*size),(x-size,y-.45*size),(x,y+.4*size),(x+.8*size,y-.4*size),(x+1.6*size,y-.7*size)],ink,.26)
    im=registered_light(im,name,S)
    im.save('edition/paper-'+name+'.png',optimize=True,dpi=(254,254))
    return im
