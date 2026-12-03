"""Pixel witnesses for the IEC screen pointers and vertical/horizontal coarse scroll."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw
from examples.make_track import COLORS, pack

ROOT = Path(__file__).resolve().parent
RGB = [tuple((rgb >> k & 15)*17 for k in (8,4,0)) for rgb in COLORS]
# Each triplet names a tile address and a constant sentinel index.
EDGES = {(0,1):4, (49,1):5, (1,0):6, (1,17):7, (0,0):8, (49,17):9}
BASE = [pack(30+i,[b for color in COLORS[8*i:8*i+8] for b in (color>>6,color&63)])
        for i in range(2)]
BASE += [pack(1,[1,i]) for i in range(16)]
BASE += [pack(6,[c,c,row,col]+[0]*12) for (col,row),c in EDGES.items()]
BASE += [pack(6,[2,3,1,1]+[0b001100]*6+[0b110011]*6)]


def initial(x,y):
    # Hand-written fixture geometry, evaluated without replaying a single command.
    if 6 <= x < 12 and 12 <= y < 24:
        middle = x in (8,9)
        upper = y < 18
        return 3 if middle==upper else 2
    return EDGES.get((x//6,y//12),1)


def expected(view,x,y,op,h,v):
    # Pull that single destination coordinate back to the pre-command fixture.
    dx,dy=(0,6,-6)[h>>4],(0,12,-12)[v>>4]
    if view=='display':
        x+=6+(h&7)
        y+=12+(v&15)
    sx,sy=x-dx,y-dy
    if not 0<=sx<300 or not 0<=sy<216:
        if op==20:
            return None,10
        sx,sy=sx%300,sy%216
    return (sx,sy),initial(sx,sy)


CASES=[(name+'-'+direction,op,h,v,'memory',x,y)
       for name,op in [('preset',20),('copy',24)]
       for direction,h,v,x,y in [('right',16,0,0,12),('left',32,0,299,12),
                                 ('down',0,16,6,0),('up',0,32,6,215),
                                 ('diagonal',16,16,0,0)]]
CASES += [('fine-x',24,2,0,'display',0,0),('fine-y',24,0,6,'display',0,0),
          ('fine-xy',20,2,6,'display',0,0),('border-right',24,16,0,'display',0,0)]


def index_at(img,x,y):
    return RGB.index(img.getpixel((x,y)))


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    observations=[]
    with tempfile.TemporaryDirectory(dir=out) as work:
        exports=Path(work)
        for name,op,h,v,view,wx,wy in CASES:
            src=out/(name+'.cdg')
            setup = BASE + ([pack(2,[11])] if name == 'border-right' else [])
            last = len(setup)
            src.write_bytes(b''.join(setup+[pack(op,[10,h,v])]))
            cmd=[sys.executable,'-B',str(ROOT/'phosphor.py')]
            target=exports/'frame.png'
            subprocess.run(cmd+['frame',str(src),'--view',view,'-o',str(target)],
                           check=True,capture_output=True)
            with Image.open(target) as img:
                indices=img.tobytes()
                w,hgt=img.size
                own_rgb=img.convert('RGBA').convert('RGB')
            filt=f'select=eq(pts\\,{last}),format=rgb24'
            pixels=subprocess.check_output(['ffmpeg','-v','error','-f','cdg','-i',str(src),
                 '-vf',filt,'-frames:v','1','-fps_mode','passthrough','-f','rawvideo','pipe:1'])
            other=Image.frombytes('RGB',(300,216),pixels)
            if view=='display':
                other=other.crop((6,12,294,204))
            rgb=other.tobytes()
            reference=bytes(expected(view,x,y,op,h,v)[1] for y in range(hgt) for x in range(w))
            assert indices==reference,name
            diff=sum(rgb[i:i+3]!=bytes(RGB[idx]) for idx,i in zip(indices,range(0,len(rgb),3)))
            first=next(((i%w,i//w) for i,idx in enumerate(indices)
                        if rgb[3*i:3*i+3]!=bytes(RGB[idx])),None)
            point=json.loads(subprocess.check_output(cmd+['pixel',str(src),'--view',view,
                                     '--xy',str(wx),str(wy)],stderr=subprocess.DEVNULL))
            source,value=expected(view,wx,wy,op,h,v)
            assert point['index']==value
            before=initial(wx+(6 if view=='display' else 0),wy+(12 if view=='display' else 0))
            observations.append(dict(case=name,packet=last,view=view,witness=[wx,wy],before=before,
                          pre_scroll_source=source,expected=value,ours=point['index'],
                          ffmpeg=index_at(other,wx,wy),raster_pixels=w*hgt,
                          oracle_mismatches=0,ffmpeg_mismatches=diff,first_ffmpeg_difference=first))
            if name=='fine-x':
                crop=(0,0,16,12)
                board=Image.new('RGB',(440,142),'#f8f5ef')
                label=ImageDraw.Draw(board)
                for i,(im,title) in enumerate([(own_rgb,'IEC pointer / Phosphor'),(other,'FFmpeg CDGraphics')]):
                    x=12+i*218
                    label.text((x,7),title,fill='#242331')
                    board.paste(im.crop(crop).resize((144,108),Image.Resampling.NEAREST),(x,27))
                board.save(out/'fine-x-crop.png')
    report={'schema':1,'ffmpeg_version':subprocess.check_output(
            ['ffmpeg','-version'],text=True).splitlines()[0],'results':observations}
    (out/'pixel-traces.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'{len(observations)} tracks; {sum(r["raster_pixels"] for r in observations)} indices agree with geometry')
    for row in observations:
        print(row['case'],row['witness'],row['before'],row['expected'],row['ffmpeg'],row['ffmpeg_mismatches'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'evidence/v2')
    run(p.parse_args().out)
