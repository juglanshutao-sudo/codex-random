"""Actual rough geometry and a low-contrast counterexample, before production."""
import json
from PIL import Image
from scipy.ndimage import label,binary_erosion
from scene import *
P["ridge"]=points(RIDGE)  # Retain the actual first-probe geometry.
P["sun"]=points(SUN)
s=5
L=labels(s)
raw={}
for width in [0,.2,.6,1.2,2.4]:
    r=round(width*s/2)
    raw[str(width)]={str(i):int(label(binary_erosion(L==i,iterations=r) if r else L==i)[1]) for i,*_ in PARTS}
def lum(rgb):
    a=np.array(rgb)/255.;return float(np.dot(np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4),[.2126,.7152,.0722]))
pal=[[(196,172,134),(177,163,141)],[(247,184,107),(26,67,80)]]
result=[]
for ii,(a,b) in enumerate(pal):
    pix=np.where(np.isin(L,[1,4,6])[:,:,None],a,b)
    Image.fromarray(pix.astype('uint8')).resize((228,267)).save(f'evidence/v0-{ii+1}.png')
    result.append((lum(a)+.05)/(lum(b)+.05))
open('evidence/v0.json','w').write(json.dumps(dict(scale_px_per_mm=s,kerf_width_mm_to_component_counts=raw,linear_luminance_contrasts=result),indent=2))
