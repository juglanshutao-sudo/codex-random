"""Build five original printed survey maps. Requires Pillow, NumPy and SciPy only to regenerate."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

out=Path(__file__).parent
W,H=1280,590
Y,X=np.mgrid[0:H,0:W]
rng=np.random.default_rng(1847)
x=X/W
y=Y/H
def channel(points):
    from scipy.interpolate import splprep,splev
    xp,yp=np.array(points).T
    curve,_=splprep([xp,yp],s=0,k=3)
    cx,cy=splev(np.linspace(0,1,1400),curve)
    pts=np.column_stack([cx*W,cy*H])
    d,idx=cKDTree(pts).query(np.column_stack([X.ravel(),Y.ravel()]))
    return d.reshape(H,W),idx.reshape(H,W)/1400

streams=[
    ([(-.1,-.03),(.14,.15),(.31,.24),(.38,.43),(.55,.54),(.68,.45),(.85,.55),(1.08,.92)],18,104),
    ([(.20,1.06),(.27,.87),(.42,.81),(.52,.67),(.55,.54)],9,18),
    ([(.55,-.02),(.59,.11),(.55,.25),(.57,.38),(.65,.45)],5,13),
    ([(-.06,.39),(.08,.44),(.21,.36),(.23,.27),(.28,.21)],4,9),
    ([(.79,-.08),(.81,.12),(.86,.24),(.82,.4),(.87,.54)],3,9),
    ([(.28,.9),(.39,.93),(.48,.92),(.50,.81),(.54,.73)],2,5),
]
z=np.full((H,W),180.)
for pts,a,b in streams:
    d,t=channel(pts)
    z=np.minimum(z,d-(a+(b-a)*t*t))
def smooth(s):
    a=gaussian_filter(rng.normal(size=(H,W)),s)
    return (a-a.mean())/a.std()
variation=smooth(19)*3.5+smooth(5)*1.6+smooth(1.8)*.7
z=z+variation+8*np.sin(9*x+3*y)-10*np.sin(12*y+5*x)
grain=rng.normal(0,2.,(H,W))+smooth(8)*1.1
colors=np.array([[90,146,145],[122,170,160],[146,187,174],[175,201,176],[209,211,167],[226,208,158],[218,206,158],[192,195,146],[162,178,132],[136,157,115],[119,146,108]])
bounds=np.array([-55,-32,-15,-4,6,16,28,44,69,100])
for level in range(5):
    h=z-(level-2)*7
    idx=np.digitize(h,bounds)
    pixels=colors[idx].astype(float)
    # Intertidal and vegetation contours follow the same scalar terrain as the fill.
    grad=np.hypot(*np.gradient(h))
    for height in [-76,-56,-43,-32,-22,-15,-8,-4,1,6,11,16,22,28,35,44,56,69,84,100,122,145]:
        line=np.clip(1-abs(h-height)/np.maximum(grad*.75,.3),0,1)*.27
        pixels=pixels*(1-line[...,None])+np.array([68,99,81])*line[...,None]
    pixels+=grain[...,None]
    im=Image.fromarray(np.uint8(np.clip(pixels,0,255))).convert('RGB')
    dr=ImageDraw.Draw(im,'RGBA')
    # Original survey hatch, silt strokes, rush clusters and water ripples.
    rg=np.random.default_rng(193)
    for i in range(21000):
        u=int(rg.integers(W));v=int(rg.integers(H));e=h[v,u]
        if e>30 and i%3==0:
            k=int(rg.integers(3,8))
            for dx in [-2,1,4]:dr.line((u,v,u+dx+1,v-k+abs(dx)//2),fill=(61,91,59,75),width=1)
        elif e>0:
            dr.ellipse((u,v,u+1.5,v+1.2),fill=(90,94,66,65))
        elif i%7==0:
            dr.arc((u,v,u+int(rg.integers(6,19)),v+2),0,175,fill=(226,237,201,115))
    im.save(out/f'water-{level}.webp',quality=86,method=5)
