"""Create the comparison from two decoded output scenes, retaining each proof's aspect ratio."""
from pathlib import Path
import argparse
from PIL import Image,ImageDraw
import json
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('before',type=Path);p.add_argument('after',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    img=Image.new('RGB',(1120,784),'#f7f4e9');d=ImageDraw.Draw(img)
    d.text((24,16),'WHERE TO STAND',fill='#9a4935',font_size=18)
    d.text((24,46),'One print design for each pair of viewing stations',fill='#203b3c',font_size=30)
    for row,path in enumerate((args.before,args.after)):
        report=json.loads((path/'report.json').read_text());cfg=json.loads((path/'job.json').read_text())
        yy=103+row*334
        for col,side in enumerate(('left','right')):
            item=next(r for r in report['views'] if r['station']==side and r['fold_delta_deg']==0)
            proof=Image.open(path/item['image']);proof.thumbnail((520,248))
            xx=24+col*547
            d.text((xx,yy),('Supplied' if row==0 else 'Selected')+'  /  '+side.title(),fill='#203b3c',font_size=19)
            img.paste(proof,(xx+(520-proof.width)//2,yy+28))
            x,z=cfg[side]
            d.text((xx,yy+284),f'x {x:+g}, z {z:g} mm   /   spill {item["wrong_source_pct"]:g}%',fill='#344e4b',font_size=18)
    img.save(args.output,quality=93)
if __name__=='__main__':main()
