from pathlib import Path
from PIL import Image
import json,math,statistics,sys
root=Path(sys.argv[1]); out=Path(__file__).parent
crop=json.loads((root/'evidence/benchmark.json').read_text())['block_detail']
sheet=Image.open(out/'bench/block-detail.png').convert('RGB')
photo=Image.open(root/'examples/portrait.png').convert('L')
original=[]; color_mask=[]; panels=[[] for _ in range(6)]
for y in range(30):
    for x in range(30):
        orig=photo.getpixel((crop['left']+x,crop['top']+y))
        original.append(orig)
        for n,panel in enumerate(panels):
            panel.append(sheet.getpixel((8+160*n+5*x+2,31+5*y+2)))
        assert panels[0][-1] == (orig,)*3
        color_mask.append(panels[1][-1]==(229,90,24))
assert sum(color_mask)==crop['missing']==196
for i,panel in enumerate(panels[2:]):
    mse=statistics.mean((o-c[0])**2 for o,c,miss in zip(original,panel,color_mask) if miss)
    psnr=10*math.log10(255**2/mse)
    print('crop column',i+3,'actual reconstructed PSNR',round(psnr,2))
    assert round(psnr,2)==(17.69,15.72,16.39,17.94)[i]
print('original crop and mask match, missing count',sum(color_mask))
