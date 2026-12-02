"""Two explicit temporal alternatives, retained as a V1 composition decision."""
from pathlib import Path
import json
from PIL import Image, ImageDraw
from tidal.core import Fluid, Config
from tidal.score import make_score
from tidal.render import plate, font

out=Path('evidence/timing-study');out.mkdir(parents=True,exist_ok=True)
page=Image.new('RGB',(1500,1050),(246,243,233));draw=ImageDraw.Draw(page)
records=[]
for row,kind in enumerate(('co_rotate','early_reverse')):
    score=make_score()
    score['forces'][0]['end']=24
    score['forces'][1]['end']=24
    score['forces'][2].update(start=21,end=45,ramp=3,strength=.085 if kind=='co_rotate' else -.145)
    score['material']['afterimage_decay']=.075
    sim=Fluid(Config(nx=96,ny=54,dye_scale=2),score)
    draw.text((30,30+row*500),kind,font=font(24),fill=(34,52,52))
    for frame in range(1728):
        sim.step()
        if sim.frame in (480,1008,1512):
            col=(480,1008,1512).index(sim.frame)
            path=out/f'{kind}-{sim.frame:04d}.png'
            im=plate(sim,(480,270));im.save(path)
            page.paste(im,(20+col*495,90+row*500))
            draw.text((20+col*495,370+row*500),f'{sim.frame/24:.0f} s',font=font(21),fill=(34,52,52))
    records.append({'kind':kind,'final':sim.last_metrics,'score':score})
    print(kind,sim.state_hash(),flush=True)
page.save(out/'comparison.png')
(out/'recipes-and-results.json').write_text(json.dumps(records,indent=2,ensure_ascii=False)+'\n')
