"""Create an unlabelled proof straight from the two embedded exhibition plates."""
import argparse,io,hashlib,random,secrets,json
from pathlib import Path
import fitz
from PIL import Image

def generate(source,large,small,answer,seed,reverse=False):
    with fitz.open(source) as doc:
        page=doc[0]
        art=[]
        for ref in page.get_images():
            if ref[2:4]!=(1520,1780):continue
            art.append((page.get_image_rects(ref[0])[0].x0,doc.extract_image(ref[0])['image']))
    assert len(art)==2
    art.sort()
    order=[0,1];random.Random(seed).shuffle(order)
    if reverse:order.reverse()
    keys=[]
    for width,height,gap,dest in [(608,712,18,large),(190,222,10,small)]:
        pair=Image.new('RGB',(2*width+gap,height),'#f4eddf')
        for side,i in enumerate(order):
            panel=Image.open(io.BytesIO(art[i][1])).convert('RGB').resize((width,height),Image.Resampling.LANCZOS)
            xy=(side*(width+gap),0)
            pair.paste(panel,xy)
            crop=pair.crop((xy[0],0,xy[0]+width,height))
            assert crop.tobytes()==panel.tobytes()
            if dest==large:keys.append({'side':('left','right')[side],'edition':('晨潮','暮汐')[i],'pixels_sha256':hashlib.sha256(crop.tobytes()).hexdigest()})
        pair.save(dest)
    answer.write_text(json.dumps({'seed':seed,'counterbalanced':reverse,'order':keys},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int);p.add_argument('--reverse',action='store_true');p.add_argument('--out',type=Path,default=Path('evidence'));a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    generate('edition/diptych.pdf',a.out/'blind-diptych.png',a.out/'blind-small.png',a.out/'answer-key.json',a.seed if a.seed is not None else secrets.randbits(32),a.reverse)
