#!/usr/bin/env python3
"""纸样反求色版 · two-ink calibration and separations."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageCms, ImageOps
from colorimetry import de00, lab_to_rgb, rgb_to_lab
from inkmodel import Model, invert, load_condition, smooth_indices, stats, validation

RGB_PROFILE = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()


def save_json(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_art(path, assume_srgb, dpi_override):
    with Image.open(path) as original:
        if getattr(original,'n_frames',1)!=1:
            raise ValueError('仅支持单帧图稿')
        orig_dpi = original.info.get('dpi')
        orient = original.getexif().get(274,1)
        img = ImageOps.exif_transpose(original)
        if img.mode!='RGB' or 'transparency' in img.info:
            raise ValueError('请提供不透明 RGB 图稿')
        if img.info.get('icc_profile'):
            source = ImageCms.ImageCmsProfile(io.BytesIO(img.info['icc_profile']))
            name = ImageCms.getProfileDescription(source).strip()
            img = ImageCms.profileToProfile(img, source, ImageCms.createProfile('sRGB'),
                                            renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
        elif assume_srgb or 'srgb' in img.info:
            name = 'sRGB (explicit)' if assume_srgb else 'PNG sRGB'
        else:
            raise ValueError('图稿缺 ICC/sRGB 色彩描述；确认后加 --assume-srgb')
        if dpi_override is not None:
            dpi = (dpi_override,dpi_override)
        elif orig_dpi:
            dpi = tuple(reversed(orig_dpi)) if orient in (5,6,7,8) else tuple(orig_dpi)
        else:
            raise ValueError('图稿无 DPI，须显式指定 --dpi')
        if len(dpi)!=2 or not np.isfinite(dpi).all() or min(dpi)<=0:
            raise ValueError('DPI 必须为正有限数')
        return np.array(img), tuple(float(x) for x in dpi), name


def put(path,array,dpi):
    img = Image.fromarray(array)
    options = {'icc_profile':RGB_PROFILE} if img.mode=='RGB' else {}
    if path.suffix=='.tif':
        options['compression'] = 'tiff_adobe_deflate'
    img.save(path, dpi=dpi, **options)


def separate(args,out):
    model = Model(args.condition,args.chart)
    if not np.isfinite([args.tolerance,args.threshold]).all() or not 0<=args.tolerance<=5 or args.threshold<=0:
        raise ValueError('色差容差取 0–5，色域阈值须为正有限数')
    art,dpi,profile = read_art(args.art,args.assume_srgb,args.dpi)
    recipes,palette = model.palette(args.levels,args.limit)
    rgb,back = np.unique(art.reshape(-1,3),axis=0,return_inverse=True)
    colors = rgb_to_lab(rgb)
    chosen,best = invert(colors,recipes,palette,args.tolerance)
    shape = art.shape[:2]
    codes = back.reshape(shape)
    target,nearest = colors[codes],best[codes]
    first = chosen[codes]
    index = first if args.no_smooth else smooth_indices(first,target,nearest,recipes,palette,args.tolerance)
    byte_inks = recipes[index]
    proof = palette[index]
    actual = de00(target,proof)
    flags = nearest>args.threshold
    for k in range(2):
        put(out/f'plate-{k+1}.png',(255-byte_inks[...,k]).astype('uint8'),dpi)
    put(out/'proof.png',lab_to_rgb(proof),dpi)
    put(out/'deltaE00.tif',actual.astype('float32'),dpi)
    put(out/'outside.png',(flags*255).astype('uint8'),dpi)
    # Heat legend is explicitly defined in report and README.
    amount = np.clip(actual/(2*args.threshold),0,1)[...,None]
    stops = np.array([[245,240,222],[232,129,53],[122,26,55]])
    heat = np.stack([np.interp(amount[...,0],[0,.5,1],stops[:,i]) for i in range(3)],axis=-1)
    put(out/'heat.png',np.rint(heat).astype('uint8'),dpi)
    save_json(out/'report.json',{'condition':model.condition,'source_sha256':{k:digest(getattr(args,k)) for k in ('condition','chart','art')},
              'size_wh':[shape[1],shape[0]],'dpi_xy':dpi,'target_profile':profile,
              'plate_polarity':'0=100% ink, 255=paper','grid_levels':args.levels,'feasible_recipes':len(recipes),
              'ink_limit_pct':args.limit,'max_exported_ink_pct':float(byte_inks.sum(axis=-1).max()*100/255),
              'tie_tolerance_de00':args.tolerance,'smooth':not args.no_smooth,'pixels_changed_by_smoothing':int(np.sum(index!=first)),
              'exported_recipe_de00':stats(actual),'best_lattice_de00':stats(nearest),
              'threshold_de00':args.threshold,'outside_pixels':int(flags.sum()),'outside_fraction':float(flags.mean()),
              'outside_definition':'white if minimum attainable lattice CIEDE2000 > threshold; 0=within',
              'heat_stops_de00':[0,args.threshold,2*args.threshold],'heat_stops_srgb':stops.tolist(),
              'validation':validation(model)})


def chart(args,out):
    cfg = load_condition(args.condition)
    if not 2<=args.levels<=9:
        raise ValueError('校准格 levels 取 2–9')
    # Odd indices supply a disjoint holdout group. Use true byte percentages on form.
    axis = np.rint(np.linspace(0,255,2*args.levels-1)).astype(int)
    side,margin = 150,90
    n=len(axis)
    plates = np.full((2,side*n+2*margin,side*n+2*margin),255,dtype=np.uint8)
    with (out/'measure.csv').open('w',newline='') as f:
        writer = csv.writer(f)
        writer.writerow('condition patch role first_pct second_pct L a b center_x_px center_y_px'.split())
        for y,b in enumerate(axis):
            for x,a in enumerate(axis):
                y0,x0=margin+y*side,margin+x*side
                for p,qty in enumerate((a,b)):
                    plates[p,y0+4:y0+side-4,x0+4:x0+side-4]=255-qty
                writer.writerow([cfg['id'],f'R{y+1}C{x+1}','fit' if x%2==0 and y%2==0 else 'holdout',
                                 100*float(a)/255,100*float(b)/255,'','','',x0+side//2,y0+side//2])
    # Off-grid binary registration crosses and an asymmetric top-left fiducial.
    for y in [45,plates.shape[1]-45]:
        for x in [45,plates.shape[2]-45]:
            plates[:,y-1:y+2,x-18:x+19]=0
            plates[:,y-18:y+19,x-1:x+2]=0
    plates[:,30:35,67:78]=0
    for k in range(2):
        put(out/f'chart-{k+1}.png',plates[k],(300,300))
    save_json(out/'condition.json',cfg)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('separate',help='图稿分版，生成软样和色差')
    for k in ('condition','chart','art','out'):
        s.add_argument('--'+k,required=True,type=Path)
    s.add_argument('--dpi',type=float)
    s.add_argument('--assume-srgb',action='store_true')
    s.add_argument('--limit',type=float,default=160)
    s.add_argument('--levels',type=int,default=33)
    s.add_argument('--threshold',type=float,default=4)
    s.add_argument('--tolerance',type=float,default=.25)
    s.add_argument('--no-smooth',action='store_true')
    c=sub.add_parser('chart',help='生成可印的两张校准格和测色表')
    c.add_argument('--condition',required=True,type=Path)
    c.add_argument('--out',required=True,type=Path)
    c.add_argument('--levels',type=int,default=5)
    args=p.parse_args()
    try:
        if args.out.exists():
            raise ValueError('输出目录已存在，请给各次运行使用新目录')
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            stage=Path(tmp)/'result'
            stage.mkdir()
            (separate if args.command=='separate' else chart)(args,stage)
            os.rename(stage,args.out)
        print(args.out)
    except (ValueError,OSError,ImageCms.PyCMSError) as exc:
        p.exit(2,f'错误：{exc}\n')


if __name__=='__main__':
    main()
