"""Swatch Seam — texture editions with traceable source pixels."""
import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image
from quilting import Settings, coordinates, edges, render
from plates import outline, proof, witness

FORMAT='swatch-seam/1'


def rgb(path):
    with Image.open(path) as im:
        if max(im.size)>8192 or im.width*im.height>16777216:
            raise ValueError("sample exceeds 8192 px per side or 16 megapixels")
        if im.mode not in ('RGB','L','P','RGBA','LA'):
            raise ValueError("sample must be an 8-bit RGB, gray or palette image")
        if im.mode in ('RGBA','LA') or 'transparency' in im.info:
            if im.convert('RGBA').getchannel('A').getextrema()!=(255,255):
                raise ValueError("sample contains transparent pixels; flatten it first")
        return np.array(im.convert('RGB'))


def digest(data):
    """Hash shape and raw interleaved samples, independent of PNG encoding."""
    return hashlib.sha256((str(data.shape)+'|').encode()+data.tobytes()).hexdigest()


def compute(src,cfg,picks=None):
    art,owner,picks,metrics=render(src,cfg,picks)
    sx,sy=coordinates(owner,picks)
    if owner.min()<0 or not np.array_equal(art,src[sy,sx]):
        raise ValueError("internal provenance mismatch")
    flat,flatowner,_,_=render(src,cfg,picks,True)
    mask,dynamic=edges(art,owner)
    _,straight=edges(flat,flatowner)
    stats={'same_old_canvas_paths':metrics,'dynamic':dynamic,'straight':straight}
    return art,owner,picks,sx,sy,flat,outline(art,mask),stats


def export(target,name,src,cfg,picks=None,expected=None):
    if target.exists():
        raise ValueError(f"destination already exists: {target}; choose a fresh directory")
    cfg.check(src)
    art,owner,picks,sx,sy,flat,marked,stats=compute(src,cfg,picks)
    hashes={key:digest(data) for key,data in [('source',src),('texture',art),('straight',flat),
            ('provenance',np.stack((owner,sx,sy)).astype('<i4'))]}
    if expected is not None and expected!=hashes:
        raise ValueError("replay verification failed: source, layout or edition changed")
    target.parent.mkdir(parents=True,exist_ok=True)
    tmp=Path(tempfile.mkdtemp(prefix='.swatch-',dir=target.parent))
    try:
        for filename,data in [('texture',art),('source',src),('straight',flat),('seams',marked)]:
            Image.fromarray(data).save(tmp/(filename+'.png'))
        np.savez_compressed(tmp/'provenance.npz',block_id=owner,source_x=sx,source_y=sy)
        doc={'format':FORMAT,'title':name,'parameters':asdict(cfg),
             'placement_fields':['output_x','output_y','source_x','source_y'],
             'placements':picks,'hashes':hashes,'metrics':stats}
        (tmp/'edition.json').write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        proof(name,src,art,marked,flat,cfg,len(picks),stats).save(tmp/'proof.png')
        tmp.rename(target)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    print(f"{target}/proof.png  ·  {len(picks)} blocks  ·  {art.shape[1]} × {art.shape[0]} pixels")


def read_edition(folder):
    doc=json.loads((folder/'edition.json').read_text(encoding='utf-8'))
    if not isinstance(doc,dict) or doc.get('format')!=FORMAT:
        raise ValueError("unsupported edition format")
    src=rgb(folder/'source.png')
    if digest(src)!=doc['hashes']['source']:
        raise ValueError("source pixels differ from the recorded source")
    cfg=Settings(**doc['parameters'])
    cfg.check(src)
    return doc,src,cfg


def publish_png(image, target):
    # Link only a fully encoded sibling file; never replace an existing edition.
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.witness-', delete=False) as f:
        stage = Path(f.name)
    try:
        image.save(stage, format='PNG')
        os.link(stage, target)
    finally:
        stage.unlink(missing_ok=True)


def trace(args):
    doc,src,cfg=read_edition(args.edition)
    x,y=args.x,args.y
    if not (0<=x<cfg.width and 0<=y<cfg.height):
        raise ValueError("coordinate outside edition; origin is top-left, axes x y")
    img=rgb(args.edition/'texture.png')
    if digest(img)!=doc['hashes']['texture']:
        raise ValueError("texture pixels differ from the edition")
    with np.load(args.edition/'provenance.npz',allow_pickle=False) as data:
        maps=np.stack([data[k] for k in ('block_id','source_x','source_y')]).astype('<i4')
    if digest(maps)!=doc['hashes']['provenance']:
        raise ValueError("provenance map differs from the edition")
    i,sx,sy=map(int,maps[:,y,x])
    row=doc['placements'][i]
    dx,dy,ox,oy=row
    if (x-dx+ox,y-dy+oy)!=(sx,sy) or not np.array_equal(img[y,x],src[sy,sx]):
        raise ValueError("stored provenance disagrees with source")
    report={'output_xy':[x,y],'block_id':i,'block_width':cfg.block,'placed_at':[dx,dy],
            'sampled_at':[ox,oy],'source_xy':[sx,sy],'rgb':img[y,x].tolist()}
    if args.png:
        publish_png(witness(src,img,x,y,sx,sy,[*row,cfg.block],i), args.png)
    print(json.dumps(report,indent=2))


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='cmd',required=True)
    new=sub.add_parser('make',help='make a new edition from a sample')
    new.add_argument('sample',type=Path)
    edit=sub.add_parser('vary',help='change controls in a copy of a saved edition')
    replay=sub.add_parser('replay',help='rebuild and check the saved placement list')
    probe=sub.add_parser('trace',help='locate one output pixel and its source block')
    for parser in (edit,replay,probe):
        parser.add_argument('edition',type=Path)
    for parser in (new,edit,replay):
        parser.add_argument('out',type=Path)
    for parser in (new,edit):
        parser.add_argument('--title')
        for field,value in asdict(Settings()).items():
            parser.add_argument('--'+field,type=type(value),default=argparse.SUPPRESS)
    probe.add_argument('x',type=int)
    probe.add_argument('y',type=int)
    probe.add_argument('--png',type=Path)
    a=ap.parse_args(argv)
    try:
        if a.cmd=='trace':
            return trace(a)
        if a.cmd=='make':
            cfg=Settings()
            src=rgb(a.sample)
            name=a.title or a.sample.stem
        else:
            doc,src,cfg=read_edition(a.edition)
            name=doc['title']
            if a.cmd=='replay':
                return export(a.out,name,src,cfg,doc['placements'],doc['hashes'])
            name=a.title or name
        for field in asdict(cfg):
            if hasattr(a,field):
                setattr(cfg,field,getattr(a,field))
        export(a.out,name,src,cfg)
    except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
        ap.exit(2,f'swatch: {exc}\n')


if __name__=='__main__':
    main()
