import numpy as np, json
from PIL import Image
from pathlib import Path
path=Path('/tmp/review-p11/P13/bench')
data=json.loads((path/'benchmark.json').read_text())
im=np.asarray(Image.open(path/'block-detail.png'))
def panel(i):
    return im[31:181:5,8+i*160:158+i*160:5]
original=panel(0)[:,:,0].astype(float);mask=np.all(panel(1)==(229,90,24),axis=2)
assert int(mask.sum())==196
pos=data['block_detail'];y,x=pos['top'],pos['left']
truth=np.array(Image.open('examples/portrait.png').convert('L'))
assert np.array_equal(truth[y:y+30,x:x+30],original)
print(pos)
for k in range(2,6):
    p=panel(k)[:,:,0].astype(float)
    print(round(10*np.log10(255**2/np.mean((original[mask]-p[mask])**2)),2))
