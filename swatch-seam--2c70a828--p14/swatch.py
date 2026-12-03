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
from plates import outline, proof, witness, protection_proof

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


def guide_edges(owner, mapped):
    """Undirected cross-block edges that touch a painted output pixel."""
    total = touched = 0
    for axis in (0,1):
        ids=owner.swapaxes(0,axis)
        vals=mapped.swapaxes(0,axis)
        cross=ids[1:]!=ids[:-1]
        touched+=int((cross & ((vals[1:]>0)|(vals[:-1]>0))).sum())
        total+=int(cross.sum())
    return {'all_edges':total,'touching_painted':touched}


def read_mask(path, src):
    with Image.open(path) as mask:
        if mask.mode not in ('L','1') or mask.size!=(src.shape[1],src.shape[0]):
            raise ValueError('use a grayscale mask matching the source dimensions')
        return np.array(mask.convert('L'))


def compute(src,cfg,picks=None, guide=None, strength=0):
    art,owner,picks,metrics=render(src,cfg,picks,guide=guide,strength=strength)
    sx,sy=coordinates(owner,picks)
    if owner.min()<0 or not np.array_equal(art,src[sy,sx]):
        raise ValueError("internal provenance mismatch")
    flat,flatowner,_,_=render(src,cfg,picks,True)
    mask,dynamic=edges(art,owner)
    _,straight=edges(flat,flatowner)
    if guide is not None:
        metrics['cut_objective']=metrics.pop('cut_ssd')
        metrics['straight_objective_on_same_overlap']=metrics.pop('straight_ssd_on_same_overlap')
    stats={'same_old_canvas_paths':metrics,'dynamic':dynamic,'straight':straight}
    return art,owner,picks,sx,sy,flat,outline(art,mask),stats


def export(target,name,src,cfg,picks=None,expected=None,guide=None,strength=0):
    if target.exists():
        raise ValueError(f"destination already exists: {target}; choose a fresh directory")
    cfg.check(src)
    if guide is not None and (type(strength) is not int or not 1 <= strength <= 16):
        raise ValueError("mask strength must be an integer from 1 to 16")
    art,owner,picks,sx,sy,flat,marked,stats=compute(src,cfg,picks,guide,strength)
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
        if guide is not None:
            Image.fromarray(guide).save(tmp/'mask.png')
            doc['guide']={'strength':strength,'sha256':digest(guide)}
            # Isolate the mask effect: replay precisely these placements without its penalty.
            baseline, prior_owner, _, _ = render(src,cfg,picks)
            prior_x,prior_y=coordinates(prior_owner,picks)
            stats['protection']={
                'unguided':guide_edges(prior_owner,guide[prior_y,prior_x]),
                'guided':guide_edges(owner,guide[sy,sx])}
            protection_proof(name,src,guide,art,baseline,marked,stats['protection']).save(tmp/'protection.png')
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
    protect=sub.add_parser('protect',help='re-cut the exact same placements using a grayscale source mask')
    protect.add_argument('edition',type=Path)
    protect.add_argument('mask',type=Path)
    protect.add_argument('out',type=Path)
    protect.add_argument('--strength',type=int,default=2)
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
        guide,strength=None,0
        if a.cmd=='make':
            cfg=Settings()
            src=rgb(a.sample)
            name=a.title or a.sample.stem
        else:
            doc,src,cfg=read_edition(a.edition)
            name=doc['title']
            if a.cmd=='protect':
                return export(a.out,name,src,cfg,doc['placements'],
                              guide=read_mask(a.mask,src),strength=a.strength)
            if 'guide' in doc:
                guide=read_mask(a.edition/'mask.png',src)
                strength=doc['guide']['strength']
                if digest(guide)!=doc['guide']['sha256']:
                    raise ValueError('guide pixels differ from the recorded mask')
            if a.cmd=='replay':
                return export(a.out,name,src,cfg,doc['placements'],doc['hashes'],guide,strength)
            name=a.title or name
        for field in asdict(cfg):
            if hasattr(a,field):
                setattr(cfg,field,getattr(a,field))
        export(a.out,name,src,cfg,guide=guide,strength=strength)
    except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
        ap.exit(2,f'swatch: {exc}\n')


if __name__=='__main__':
    main()
