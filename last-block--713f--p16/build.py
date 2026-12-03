"""Build the web atlas, signed edition, proofs and mirror-face cutting sheets."""
import argparse, base64, json, math, struct
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from artwork import compose, W, H, GAP
from witness import locate, witness_sheet
from booklet import make_book
from press import INKS, PAPER, Ink, palette, reductions, shift, coat, fit, soften_single_cells

OUT=Path('output')
REGISTER=((0,0),(2,-1),(-2,1),(1,1))
CN=('稻黄','陶红','汊青','夜墨')
LABELS=('伏岸','蹬水','越汊')
EN=('AT THE BANK','LIFT FROM WATER','OVER THE CHANNEL')
SERIF='/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'
SANS='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'

def font(size,serif=False):
    return ImageFont.truetype(SERIF if serif else SANS,size,index=2)

def to_image(a):
    return Image.fromarray(np.rint(a).clip(0,255).astype('uint8'))

def jpeg(im,path):
    im.save(path,quality=89,subsampling=0,optimize=True)

def print_surfaces(depth,inks,offsets,seed=91,strength=.92):
    h,w=depth.shape
    rng=np.random.default_rng(seed)
    substrate=rng.normal(0,1.15,(h,w,1))
    paper=np.clip(np.asarray(PAPER)[None,None,:]+substrate,0,255)
    grain=rng.normal(0,.026,(h,w))
    # Close short horizontal grain filaments to mimic interrupted ink pickup.
    fibres=rng.random((h,w))<.006
    for k in (1,2,3,4):
        grain-=shift(fibres,k,0)*.052
    for (removed,relief),ink,(dx,dy) in zip(reductions(depth,len(inks)),inks,offsets):
        variation=grain+rng.normal(0,.019,(h,w))+rng.normal(0,.013,(h,1))
        coverage=shift(np.clip(strength+variation,0,1)*relief,dx,dy)
        paper=coat(paper,ink,coverage)
        yield removed,relief,to_image(paper)

def rects(mask):
    active={}
    for y,row in enumerate(mask):
        edge=np.flatnonzero(np.diff(row,prepend=False,append=False))
        runs=set(zip(edge[::2],edge[1::2]))
        for (left,right),top in list(active.items()):
            if (left,right) not in runs:
                yield int(left),top,int(right-left),y-top
                del active[(left,right)]
        for run in sorted(runs):
            active.setdefault(run,y)
    for (left,right),top in active.items():
        yield int(left),top,int(right-left),len(mask)-top

def cut_sheet(out,remove,stage):
    """SVG unit is one target grid cell. Cutting face looks left-to-right reversed."""
    h,w=remove.shape
    path=''.join(f'M{x} {y}h{a}v{b}h-{a}Z' for x,y,a,b in rects(remove[:,::-1]))
    mm=260; margin=34
    out.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{(w+2*margin)*mm/w:.4f}mm" height="{(h+102)*mm/w:.4f}mm" viewBox="{-margin} -60 {w+margin*2} {h+102}">
<title>Block face / cut {stage} / black is newly removed</title>
<rect x="{-margin}" y="-60" width="{w+2*margin}" height="{h+102}" fill="white"/>
<text x="0" y="-22" font-family="sans-serif" font-size="20">CUT 0{stage}   /   BLACK = REMOVE NOW   /   MIRRORED BLOCK FACE   /   IMAGE WIDTH 260 mm</text>
<rect width="{w}" height="{h}" fill="none" stroke="#aaa"/>
<path id="new-cut" fill="black" d="{path}"/>
<path d="M-20 0h14m-7 -7v14 M{w+6} 0h14m-7 -7v14 M-20 {h}h14m-7 -7v14 M{w+6} {h}h14m-7 -7v14" fill="none" stroke="black" stroke-width="2"/>
<path d="M0 {h+20}h{w*10/mm:.5f}" stroke="black" stroke-width="3"/>
<text x="{w*10/mm+8:.2f}" y="{h+26}" font-family="sans-serif" font-size="16">10 mm</text></svg>''',encoding='utf8')

def board_visual(removed,relief):
    h,w=relief.shape
    y,x=np.ogrid[:h,:w]
    grain=(2.3*np.sin(y*.63+np.sin(x*.019+y*.031)*1.4)+1.5*np.sin(y*2.3+x*.003))
    base=np.full((h,w,3),[217.,190.,148.])
    base[removed]=[177,89,56]
    base[relief]=[60,70,59]
    return to_image((base+grain[:,:,None])[:,::-1])

def folio(im,stage=None):
    w,h=im.size
    full=Image.new('RGB',(w+112,h+222),(246,241,228))
    d=ImageDraw.Draw(full)
    d.text((56,23),'最后一块版    /    SINGLE-BLOCK REDUCTION',font=font(20),fill='#453e32')
    d.text((w+52,23),'过 汊     /     CROSSING THE CHANNEL',font=font(20),fill='#453e32',anchor='ra')
    full.paste(im,(56,74)); colw=(w+28)//3
    for i,(l,en) in enumerate(zip(LABELS,EN)):
        xx=56+i*colw
        d.text((xx,h+87),l,font=font(31,True),fill='#24332e')
        d.text((xx,h+140),en,font=font(16),fill='#514d40')
    d.line([(56,h+180),(w+56,h+180)],fill='#968975')
    d.text((56,h+184),'一块版  ·  四次上墨  ·  三幅连续动作',font=font(17),fill='#514d40')
    d.text((w+56,h+184),'数字试印   /   01',font=font(17),fill='#514d40',anchor='ra')
    return full

def grid_data(depth):
    data=bytearray()
    for row in depth:
        edges=np.flatnonzero(np.diff(row.astype('int16')))
        start=0
        for end in (*list(edges+1),len(row)):
            data.extend(struct.pack('<HB',int(end-start),int(row[start])))
            start=end
    return base64.b64encode(data).decode()

def lab_stress(depth, nominal,spot):
    cases=[]
    tiles=[]
    for name,offsets,pressure in [
        ('aligned',[(0,0)]*4,.92),('edition',REGISTER,.92),
        ('slip-12',[(0,0),(12,-8),(-12,6),(8,3)],.92),
        ('dry-pull',REGISTER,.53)]:
        *_,im=list(print_surfaces(depth,INKS,offsets,strength=pressure))[-1]
        if name=='aligned':
            witness_sheet(im,nominal,spot,font).save(OUT/'witness.png',optimize=True)
        delta=np.abs(np.asarray(im).astype('int16')-np.asarray(nominal).astype('int16'))
        cases.append(dict(case=name,offsets=offsets,pressure=pressure,
                          mean_abs_rgb=round(float(delta.mean()),4),changed_over_12=int((delta.max(axis=2)>12).sum())))
        tiles.append(im.crop((270,220,470,350)).resize((400,260)))
    sheet=Image.new('RGB',(840,645),(246,241,228));d=ImageDraw.Draw(sheet)
    for k,(tile,item) in enumerate(zip(tiles,cases)):
        x=14+(k%2)*416; y=10+(k//2)*315
        sheet.paste(tile,(x,y)); d.text((x,y+265),item['case'],fill='#253431',font=font(24))
    jpeg(sheet,OUT/'pressure.jpg')
    return cases

def edition():
    OUT.mkdir(exist_ok=True)
    depth=compose()
    h,w=depth.shape
    cols=palette(INKS)
    nominal=None
    records=[]
    for i,(cut,relief,im) in enumerate(print_surfaces(depth,INKS,REGISTER),1):
        name=f'{i:02}'
        jpeg(im,OUT/f'proof-{name}.jpg')
        jpeg(board_visual(cut,relief),OUT/f'block-{name}.jpg')
        cut_sheet(OUT/f'cut-{name}.svg',cut,i)
        records.append(dict(stage=i,ink=INKS[i-1].name,new_cut=int(cut.sum()),remaining=int(relief.sum()),
                            offset=REGISTER[i-1],nominal_prefix_rgb=np.rint(cols[i]).astype(int).tolist()))
        nominal=im
    jpeg(folio(nominal),OUT/'edition.jpg')
    Image.fromarray(depth).save(OUT/'depth.png',optimize=True)
    spot=locate(depth,REGISTER)
    cases=lab_stress(depth,nominal,spot)
    report=dict(grid=[w,h],image_width_mm=260,mirror='horizontal, entire block',
                base_pressure=.92,grain_seed=91,inks=[i.__dict__ for i in INKS],paper=PAPER,states=records,
                stress=cases,witness=spot)
    (OUT/'run.json').write_text(json.dumps(report,indent=2))
    (OUT/'atlas.js').write_text('window.ATLAS='+json.dumps(dict(report=report,compressedGrid=grid_data(depth)),separators=(',',':'))+';')
    make_book(OUT,report,font)
    return report

def custom(args):
    folder=Path(args.out)
    if folder.exists() and any(folder.iterdir()):
        raise ValueError('choose an empty output directory')
    with Image.open(args.target) as src:
        if src.width*src.height>2500000 or src.width>65535: raise ValueError('target limit 2.5M pixels and width <=65535')
        target=np.array(src.convert('RGB'))
    count=args.inks or 4
    selected=INKS[:count]
    if count==5:
        selected=(*INKS,Ink('umber',(110,78,40),.78))
    if args.inks_json:
        rows=json.loads(Path(args.inks_json).read_text())
        if not isinstance(rows,list) or not 2<=len(rows)<=5:raise ValueError('use 2–5 ink objects')
        selected=[]
        for row in rows:
            rgb=row['rgb'];a=row['opacity'];name=row['name']
            if not isinstance(name,str) or not name.strip() or len(rgb)!=3 or not all(type(n) is int and 0<=n<=255 for n in rgb) or not (0<a<=1):
                raise ValueError('ink requires a name, three RGB integers 0–255 and opacity in (0,1]')
            selected.append(Ink(name,tuple(rgb),a))
        if len({i.name for i in selected})!=len(selected):raise ValueError('use distinct ink names')
    if not np.isfinite(args.island_budget) or args.island_budget<0:raise ValueError('nonnegative finite island budget required')
    reserved=np.full(target.shape[:2],-1)
    for file,val in [(args.paper_mask,0),(args.final_mask,len(selected))]:
        if file:
            with Image.open(file) as m:
                m=np.asarray(m.convert('L'))>127
            if m.shape!=reserved.shape or np.any(m&(reserved>=0)):
                raise ValueError('constraint masks must match target and not overlap')
            reserved[m]=val
    score,order,dep=fit(target,selected,reserved)
    dep,merged=soften_single_cells(dep,target,order,reserved>=0,args.island_budget)
    folder.mkdir(exist_ok=True,parents=True)
    ideal=np.rint(palette(order)[dep]).astype('uint8')
    Image.fromarray(ideal).save(folder/'fit.png')
    Image.fromarray(dep).save(folder/'depth.png')
    for i,(cut,relief) in enumerate(reductions(dep,len(order)),1):
        cut_sheet(folder/f'cut-{i:02}.svg',cut,i)
    distance=np.sqrt(((target.astype(float)-ideal.astype(float))**2).sum(axis=2))
    misses=distance>3
    Image.fromarray((misses*255).astype('uint8')).save(folder/'out-of-range.png')
    report=dict(order=[ink.name for ink in order],inks=[ink.__dict__ for ink in order],
                exact_fit_sse=score,merged_single_cells=merged,
                output_sse=float(((target-palette(order)[dep])**2).sum()),
                paper_to_final_swatches=np.rint(palette(order)).astype(int).tolist(),
                unmatched_pixels_over_rgb_distance_3=int(misses.sum()))
    rendered=json.dumps(report,indent=2)
    (folder/'fit.json').write_text(rendered)
    print(rendered)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    subs.add_parser('edition')
    p=subs.add_parser('fit')
    p.add_argument('target')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--inks',type=int,choices=[2,3,4,5])
    group.add_argument('--inks-json',help='JSON array of 2–5 named ink colours')
    p.add_argument('--island-budget',type=float,default=0,help='per-cell extra squared RGB error for optional isolated-cell merging')
    p.add_argument('--paper-mask');p.add_argument('--final-mask');p.add_argument('--out',required=True)
    args=parser.parse_args()
    if args.command=='edition': print(json.dumps(edition()['states'],indent=2))
    else: custom(args)
