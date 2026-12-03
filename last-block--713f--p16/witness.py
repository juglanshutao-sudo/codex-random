"""Find a paper point which skips one ink although no relief can return."""
import numpy as np
from PIL import Image, ImageDraw
from press import shift

def trace(depth,offsets):
    code=np.zeros_like(depth,dtype='uint8')
    for i,(dx,dy) in enumerate(offsets):
        code|=shift((depth>i).astype('uint8'),dx,dy)<<i
    return code

def locate(depth,offsets):
    code=trace(depth,offsets)
    aligned=trace(depth,[(0,0)]*len(offsets))
    prefix=[(1<<k)-1 for k in range(len(offsets)+1)]
    area=lambda grid:int((~np.isin(grid,prefix)).sum())
    # Choose a four-colour area near the wader's beak which missed only the third ink.
    ys,xs=np.nonzero((depth==4)&(code==11))
    if not len(xs):
        raise ValueError('edition contains no four-colour witness of a skipped third ink')
    k=np.argmin((xs-396)**2+(ys-265)**2)
    x,y=int(xs[k]),int(ys[k])
    return dict(paper=[x,y],designed_depth=int(depth[y,x]),actual_bits=int(code[y,x]),
                nonprefix_aligned=area(aligned),nonprefix_registered=area(code),
                source_depths=[int(depth[y-dy,x-dx]) for dx,dy in offsets])

def witness_sheet(aligned,registered,spot,font):
    x,y=spot['paper']; mul=8; halfw=31; halfh=22
    width=(2*halfw+1)*mul; height=(2*halfh+1)*mul
    full=Image.new('RGB',(2*width+44,height+85),(246,241,228)); d=ImageDraw.Draw(full)
    for i,(im,label) in enumerate([(aligned,'完全对齐 · 四道都接到'),(registered,'成品偏移 · 第三道落空')]):
        xx=14+i*(width+16)
        crop=im.crop((x-halfw,y-halfh,x+halfw+1,y+halfh+1))
        crop=crop.resize((width,height),Image.Resampling.NEAREST)
        full.paste(crop,(xx,13))
        cx=xx+halfw*mul;cy=13+halfh*mul
        d.rectangle((cx-2,cy-2,cx+mul+1,cy+mul+1),outline='#253530',width=2)
        d.rectangle((cx-1,cy-1,cx+mul,cy+mul),outline='white',width=1)
        d.text((xx,height+24),label,font=font(25),fill='#27332e')
    return full
