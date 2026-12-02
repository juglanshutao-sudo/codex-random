import math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,sys.argv[1])
from geometry import Shape
from diagnostics import directional_limits
t=np.arange(65536)*2*np.pi/65536
n=np.radians([0,90,45,135]); normals=np.stack([np.cos(n),np.sin(n)])
mx=0.0; count=0
for kind,w,h in [('circle',17,17),('ellipse',31,3),('ellipse',4,23),('rectangle',19,5)]:
    pts=(np.array([[-w/2,-h/2],[-w/2,h/2],[w/2,h/2],[w/2,-h/2]]) if kind=='rectangle' else np.stack([w*np.cos(t)/2,h*np.sin(t)/2],axis=1))
    for a in [-45.2,-1e-15,0,13,105.3,278,721]:
        c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
        widths=np.ptp(pts@np.array([[c,s],[-s,c]])@normals,axis=0)
        truth=[2*sum(widths[:2]),np.pi/2*sum(widths[:2]),np.pi/4*sum(widths)]
        obs=directional_limits(Shape(kind,w,h),a)
        for f,v in zip(('edges','crofton2','crofton4'),truth):
            mx=max(mx,abs(v-obs[f])/obs[f]); count+=1
assert mx<2e-9
print('sampled boundary projection, outputs',count,'max relative delta',mx)
