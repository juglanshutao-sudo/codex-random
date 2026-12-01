"""Independently rasterize full SVG and three films, then compare knockout ink coverage."""
from pathlib import Path
import json, subprocess, tempfile
from PIL import Image
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    got=subprocess.run(['node','-e',"""
const fs=require('node:fs'),K=require('./engine.js'),p=K.presets[0];
for(let i=0;i<=3;i++)fs.writeFileSync(process.argv[1]+'/'+i+'.svg',K.render(p,i));
console.log(JSON.stringify(K.palettes[p.palette]));
""",td],cwd=root,text=True,capture_output=True,check=True)
    pal=json.loads(got.stdout)
    colors=[tuple(bytes.fromhex(c[1:])) for c in pal['colors']+[pal['paper']]]
    images=[]
    for i in range(4):
        file=dest/f'{i}.png'
        subprocess.run(['inkscape',str(dest/f'{i}.svg'),'--export-width=720','--export-height=516',f'--export-filename={file}'],check=True,capture_output=True)
        images.append(Image.open(file).convert('RGBA'))
    compared=boundary=0
    for y in range(115,435):
        for x in range(40,680):
            alphas=[im.getpixel((x,y))[3] for im in images[1:]]
            if any(a not in (0,255) for a in alphas):
                boundary+=1
                continue
            assert sum(a==255 for a in alphas)<=1,(x,y,alphas)
            i=alphas.index(255) if 255 in alphas else 3
            assert images[0].getpixel((x,y))[:3]==colors[i],(x,y,alphas,images[0].getpixel((x,y)),colors[i])
            compared+=1
    assert compared>190_000
    for im in images[1:]:
        assert im.getpixel((0,0))[3]==0
        for x,y in [(21,25),(699,25),(21,493),(699,493)]:
            assert im.getpixel((x,y))[3]>0
    print(json.dumps({'renderer':subprocess.check_output(['inkscape','-V'],text=True).strip(),'opaque_or_clear_art_pixels_compared':compared,
      'antialiased_edge_pixels_excluded':boundary,'unintended_ink_overlaps':0,'color_mismatches':0,
      'transparent_films':3,'registration_targets_per_film':4},indent=2))
