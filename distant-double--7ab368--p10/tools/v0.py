"""First plate feasibility study. Keep this recipe frozen as an historical experiment."""
from pathlib import Path
import subprocess, tempfile, json
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
root=Path(__file__).resolve().parents[1]
dest=root/'evidence/v0'
def source(name, d):
    out=Path(d)/f'{name}.png'
    subprocess.run(['inkscape',str(root/f'sources/{name}.svg'),'-o',str(out)],capture_output=True,check=True)
    return np.asarray(Image.open(out).convert('L'),dtype=float)/255
def shrink(x, width):
    im=Image.fromarray(np.rint(x*255).clip(0,255).astype('uint8'))
    return np.asarray(im.resize((width,3*width//4),Image.Resampling.BOX),dtype=float)/255
with tempfile.TemporaryDirectory() as d:
    a,b=source('hourglass',d),source('moth',d)
    results=[]
    for blur,detail in [(4,1),(9,2),(15,4)]:
        low=0.56+0.24*gaussian_filter(a,blur)
        high=0.85*(b-gaussian_filter(b,detail))
        total=low+high
        results.append(dict(low_sigma=blur,high_sigma=detail,clipped_fraction=float(np.mean((total<0)|(total>1))),detail_rms=float(np.sqrt(np.mean(high**2))),detail_rms_at_40px=float(np.sqrt(np.mean((shrink(total,40)-shrink(low,40))**2)))))
        if blur==9:
            Image.fromarray((255*total.clip(0,1)).astype('uint8')).save(dest/'prototype.png')
    Image.fromarray(((a+b)*127.5).astype('uint8')).save(dest/'equal-overlay.png')
    (dest/'sweep.json').write_text(json.dumps(results,indent=2)+'\n')
    print(results)
