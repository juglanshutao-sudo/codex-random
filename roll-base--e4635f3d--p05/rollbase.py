#!/usr/bin/env python3
"""Roll Base • calibrate, proof and select linear 16-bit negative scans."""
import argparse
import copy
import csv
import hashlib
import json
import math
import os
import shutil
import struct
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

CHANNELS = 'RGB'
BITS = {'sensor_dark': 1, 'sensor_light': 2, 'above_base': 4, 'output_white': 8, 'output_black': 16}


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def write_json(path, value):
    payload = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    with tempfile.NamedTemporaryFile('w', encoding='utf8',dir=path.parent, delete=False) as f:
        f.write(payload)
    os.replace(f.name, path)


def require_fields(record, names, where):
    if not isinstance(record, dict):
        raise ValueError(f'{where}: expected a JSON object. Restore an intact recipe.')
    missing = [name for name in names if name not in record]
    if missing:
        raise ValueError(f"{where}: missing {', '.join(missing)}. Restore an intact recipe.")


def in_range(value, maximum):
    return type(value) in (int, float) and 0 < value <= maximum


def load(path):
    try:
        r = json.loads(path.read_text(encoding='utf8'))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f'{path}: invalid JSON recipe ({exc}). Restore an intact recipe.') from exc
    require_fields(r, ('format','linear_confirmed','frames','samples','span_OD','lock'), 'Recipe')
    if r['format'] != 'rollbase/1' or r['linear_confirmed'] is not True:
        raise ValueError('Expected rollbase/1 linear RGB recipe. Recreate with init --linear.')
    if not isinstance(r['frames'], list) or not r['frames']:
        raise ValueError('Recipe.frames: expected a nonempty list of scans.')
    if not in_range(r['span_OD'], 6):
        raise ValueError('Recipe.span_OD: expected a number in (0, 6].')
    frames = {}
    for index, f in enumerate(r['frames']):
        require_fields(f, ('id','path','size','sha256','crop','check','gain','bypass'), f'frames[{index}]')
        fid = f['id']
        if not isinstance(fid, str) or not fid.isascii() or not fid.isdigit() or fid in frames:
            raise ValueError(f'frames[{index}].id: expected a unique numeric string.')
        frames[fid] = f
        if not isinstance(f['path'], str) or not f['path'] or '\x00' in f['path']:
            raise ValueError(f'{fid} path: expected a TIFF filename.')
        sha = f['sha256']
        if not isinstance(sha, str) or len(sha)!=64 or any(ch not in '0123456789abcdef' for ch in sha):
            raise ValueError(f'{fid} sha256: expected the original TIFF digest.')
        if not isinstance(f['size'], list) or len(f['size'])!=2 or not all(type(n) is int and n>0 for n in f['size']):
            raise ValueError(f'{fid} size: expected [width, height] in source pixels.')
        region(f, f['crop'], 'crop')
        if f['check'] is not None:
            region(f, f['check'], 'check')
        if not isinstance(f['gain'],list) or len(f['gain'])!=3 or not all(in_range(g,8) for g in f['gain']):
            raise ValueError(f'{fid} gain: expected three numbers in (0, 8].')
        if type(f['bypass']) is not bool or ('span_OD' in f and not in_range(f['span_OD'],6)):
            raise ValueError(f'{fid}: expected a boolean bypass and a frame span in (0, 6] when supplied.')
    if not isinstance(r['samples'], dict):
        raise ValueError('Recipe.samples: expected an object with source regions.')
    for key, sample in r['samples'].items():
        require_fields(sample, ('frame','rect'), f'samples.{key}')
        if key not in ('base_a','base_b','neutral') or not isinstance(sample['frame'],str) or sample['frame'] not in frames:
            raise ValueError(f'samples.{key}: unknown sample or source frame. Restore an intact recipe.')
        region(frames[sample['frame']], sample['rect'], key)
    return r


def seal(recipe):
    data = {k:v for k,v in recipe.items() if k!='lock'}
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def calibration_digest(record):
    # Includes the recipe configuration digest as well as all measured values.
    fields = {k:v for k,v in record.items() if k != 'record_sha256'}
    return hashlib.sha256(json.dumps(fields,sort_keys=True,allow_nan=False).encode()).hexdigest()


def frame(recipe, fid):
    for f in recipe['frames']:
        if f['id']==fid:
            return f
    raise ValueError(f'No frame {fid}; see list for available IDs.')


def header(tif):
    if len(tif.pages)!=1:
        raise ValueError('Expected one RGB image per TIFF. Split multi-page TIFFs into frames.')
    p = tif.pages[0]
    if p.photometric!=2 or p.dtype.kind!='u' or p.dtype.itemsize!=2 or p.samplesperpixel!=3 or p.bitspersample!=16:
        raise ValueError('Expected linear unsigned 16-bit RGB TIFF with three channels. Reconvert source.')
    if p.tags.valueof('Orientation',1)!=1:
        raise ValueError('Apply TIFF orientation to pixels and save top-left oriented input.')
    return p


class SourceReadError(ValueError):
    def __init__(self, message, state, observed_sha256):
        super().__init__(message)
        self.state = state
        self.observed_sha256 = observed_sha256


def pixels(recipe_path, f):
    src = recipe_path.parent / f['path']
    observed = None
    try:
        with src.open('rb') as stream:
            observed = hashlib.file_digest(stream, 'sha256').hexdigest()
            if observed != f['sha256']:
                raise SourceReadError(f"{f['id']} source changed: {src.name}. Restore the indexed TIFF.",
                                      'changed', observed)
            stream.seek(0)
            with tifffile.TiffFile(stream) as tif:
                page = header(tif)
                if [page.imagewidth, page.imagelength] != f['size']:
                    raise ValueError('TIFF dimensions differ from the indexed size')
                image = page.asarray()
                return image.transpose(1,2,0) if page.planarconfig==2 else image
    except SourceReadError:
        raise
    except FileNotFoundError as exc:
        raise SourceReadError(f"{f['id']} source missing: {src.name}. Restore the indexed TIFF.",
                              'missing', None) from exc
    except (OSError, ValueError, EOFError, RuntimeError, struct.error, zlib.error) as exc:
        detail = (exc.strerror or type(exc).__name__) if isinstance(exc, OSError) else str(exc)
        raise SourceReadError(f"{f['id']} cannot read {src.name}: {detail}", 'unreadable', observed) from exc


def region(f, rect, name):
    if not isinstance(rect,(tuple,list)) or len(rect)!=4 or not all(type(i)==int for i in rect):
        raise ValueError(f"{f['id']} {name}: enter x y width height in source pixels")
    x,y,w,h = rect
    if min(x,y)<0 or min(w,h)<1 or x+w>f['size'][0] or y+h>f['size'][1]:
        raise ValueError(f"{f['id']} {name} {rect} outside {f['size']}; use map to locate it.")
    return np.s_[y:y+h,x:x+w]


def patch(im,f,rect,name,base_patch):
    sl = region(f,rect,name)
    a = im[sl].reshape(-1,3).astype('float64')/65535
    if len(a)<16:
        raise ValueError(f'{name} {rect}: use at least 16 pixels')
    interior = (a>1/65535)&(a<65534/65535)
    invalid = 1-interior.mean(axis=0)
    # Only complete, finite, unclipped RGB observations enter the estimate.
    valid = a[interior.all(axis=1)]
    if len(valid)<16:
        bad = ''.join(c for c,p in zip(CHANNELS,invalid) if p>0)
        raise ValueError(f'{name} {rect}: sensor clipping {bad}, fewer than 16 valid samples; replace region')
    q05,med,q95 = np.percentile(valid,[5,50,95],axis=0)
    spread = np.log10(q95/q05)
    bad = (invalid>.02) | ((spread>.085) if base_patch else False)
    if bad.any():
        raise ValueError(f'{name} {rect}: replace suspect {"".join(np.asarray(list(CHANNELS))[bad])} region; '
                         f'clipped={invalid.round(4).tolist()} spreadOD={spread.round(4).tolist()}')
    return med, {'rect':rect,'valid':len(valid),'seen':len(a),'median':med.tolist(),'spread_OD':spread.tolist(),'clipped_fraction':invalid.tolist()}


def srgb(a):
    return np.where(a<=.0031308,12.92*a,1.055*np.power(a,1/2.4)-.055)


def initialize(args):
    out = args.recipe
    if out.exists():
        raise ValueError('Recipe exists; use another path or reopen with list.')
    files = sorted(p for p in args.folder.iterdir() if p.is_file() and p.suffix.lower() in ('.tif','.tiff'))
    if not files:
        raise ValueError('No .tif or .tiff files found.')
    frames=[]
    for i,src in enumerate(files,1):
        with tifffile.TiffFile(src) as tif:
            p=header(tif); size=[p.imagewidth,p.imagelength]
        frames.append({'id':f'{i:02}','path':os.path.relpath(src,out.parent),'size':size,'sha256':digest(src),
                       'crop':[0,0,*size],'check':None,'gain':[1,1,1],'bypass':False})
    write_json(out,{'format':'rollbase/1','linear_confirmed':True,'frames':frames,'samples':{},'span_OD':1.4,'lock':None})
    print(f'{out}: {len(frames)} frame(s). Use map, set the two base samples and neutral, then lock.')


def edit(args):
    r=load(args.recipe); f=frame(r,args.id); changed=False
    for key in ['base_a','base_b','neutral','check','crop']:
        rect=getattr(args,key)
        if rect is None: continue
        region(f,rect,key); changed=True
        if key in ['check','crop']: f[key]=rect
        else: r['samples'][key]={'frame':f['id'],'rect':rect}
    if args.clear_check: f['check']=None; changed=True
    if args.gain:
        if not all(math.isfinite(v) and 0<v<=8 for v in args.gain): raise ValueError('Gain must be in (0, 8].')
        f['gain']=args.gain; changed=True
    if args.span is not None:
        if not math.isfinite(args.span) or not 0<args.span<=6: raise ValueError('Span must be in (0, 6] OD.')
        r['span_OD']=args.span; changed=True
    if args.shared_span:
        f.pop('span_OD',None); changed=True
    if args.bypass is not None: f['bypass']=args.bypass=='on'; changed=True
    if not changed: raise ValueError('Provide a region or setting; see set -h.')
    r['lock']=None; write_json(args.recipe,r); print('Draft saved. Run lock to measure the current samples.')


def density(raw,base):
    return -np.log10(np.maximum(raw,1)/65535/base)


def measure_calibration(path, r):
    measurements={}; medians={}; current=None; im=None
    sample_keys=['base_a','base_b','neutral']
    for key in sample_keys:
        if key not in r['samples']: raise ValueError('Missing '+key+'; use map and set.')
        s=r['samples'][key]; f=frame(r,s['frame'])
        if current!=f['id']:
            try:
                im=pixels(path,f)
            except (OSError,ValueError) as exc:
                raise ValueError(f"{key} on frame {f['id']}: {exc}. Restore the reference TIFF or select a valid sample and lock again.") from exc
            current=f['id']
        medians[key],measurements[key]=patch(im,f,s['rect'],current+' '+key,key!='neutral')
    a,b = (r['samples'][k] for k in sample_keys[:2]); ax,ay,aw,ah=a['rect']; bx,by,bw,bh=b['rect']
    if a['frame']==b['frame'] and ax<bx+bw and bx<ax+aw and ay<by+bh and by<ay+ah:
        raise ValueError('Base A and B overlap. Choose two independent pieces of film border.')
    diff=np.abs(np.log10(medians['base_a']/medians['base_b']))
    if (diff>.045).any():
        raise ValueError(f"Base A {a} and B {b} disagree in {''.join(c for c,d in zip(CHANNELS,diff) if d>.045)}; "
                         f'pair deltaOD={diff.round(4).tolist()}. Replace a suspect region and lock again.')
    base=(medians['base_a']+medians['base_b'])/2; neutral=-np.log10(medians['neutral']/base)
    if (neutral<.025).any(): raise ValueError('Neutral too close to base. Select a neutral midtone.')
    gain=np.median(neutral)/neutral
    return {'base':base.tolist(),'gain':gain.tolist(),'measurements':measurements,'pair_delta_OD':diff.tolist(),'configuration':seal(r)}


def lock(args):
    r=load(args.recipe)
    record=measure_calibration(args.recipe,r)
    record['record_sha256']=calibration_digest(record)
    r['lock']=record
    write_json(args.recipe,r)
    print('Locked base',np.round(record['base'],5).tolist(),'gain',np.round(record['gain'],4).tolist())


def font(size):
    return ImageFont.load_default(size=size)


def make_map(args):
    r=load(args.recipe); f=frame(r,args.id); data=pixels(args.recipe,f)
    h,w=data.shape[:2]; scale=min(1,1200/w,850/h); tw,th=round(w*scale),round(h*scale)
    iy=(np.arange(th)*h/th).astype(int); ix=(np.arange(tw)*w/tw).astype(int)
    rgb=data[iy[:,None],ix]/65535
    # Display exposure only. Coordinates and measurements always use the source.
    pos=Image.fromarray(np.rint(srgb(np.clip(rgb,0,1))*255).astype('uint8'))
    sheet=Image.new('RGB',(max(440,tw+70),th+114),'#18232a'); sheet.paste(pos,(48,60)); d=ImageDraw.Draw(sheet)
    d.text((14,9),f"SOURCE   {f['id']}   /   {Path(f['path']).name}   /   {w} x {h}",fill='white',font=font(16))
    for i in range(5):
        x=int((w-1)*i/4); y=int((h-1)*i/4); dx=48+round(x*tw/w); dy=60+round(y*th/h)
        d.text((dx,43),str(x),fill='#b3c3c9',font=font(11),anchor='ma'); d.text((43,dy),str(y),fill='#b3c3c9',font=font(11),anchor='rm')
    regions={k:v['rect'] for k,v in r['samples'].items() if v['frame']==f['id']}
    if f['check']: regions['check']=f['check']
    regions['crop']=f['crop']
    for k,rect in regions.items():
        x,y,rw,rh=rect; color={'base_a':'#48f7db','base_b':'#85ff70','neutral':'#ffbaf1','check':'#ff884d','crop':'#ffffff'}[k]
        box=(48+round(x*tw/w),60+round(y*th/h),48+round((x+rw)*tw/w)-1,60+round((y+rh)*th/h)-1)
        d.rectangle((box[0],box[1],max(box[0],box[2]),max(box[1],box[3])),outline=color,width=1)
        if k!='crop': d.text((box[0]+1,max(60,box[1]-13)),k,fill=color,stroke_width=1,stroke_fill='#121619',font=font(11))
    d.text((14,th+79),'Source pixels  /  top-left origin  /  rectangles: x y width height',font=font(13),fill='#b3c3c9')
    if args.output.exists(): raise ValueError('Map output already exists; choose a new filename.')
    sheet.save(args.output,format='PNG'); print(args.output)


def transform(im, f, recipe):
    crop=im[region(f,f['crop'],'crop')]; base=np.array(recipe['lock']['base']); gain=np.array(recipe['lock']['gain'])*f['gain']
    pos=np.empty_like(crop); mask=np.zeros(crop.shape,dtype='uint8'); span=f.get('span_OD',recipe['span_OD'])
    for y in range(0,len(crop),128):
        block=crop[y:y+128]; mapped=density(block.astype('float64'),base)*gain/span
        flags=mask[y:y+128]
        pos[y:y+128]=np.rint(65535*srgb(mapped.clip(0,1))).astype('uint16')
        for condition,kind in [(block<=1,'sensor_dark'),(block>=65534,'sensor_light'),(block/65535>base*1.04,'above_base'),(mapped>1,'output_white'),(pos[y:y+128]==0,'output_black')]:
            flags[condition]|=BITS[kind]
    return pos,mask


def metrics(mask,f):
    x,y,*_=f['crop']; counts={}; rows=[]
    for key,bit in BITS.items():
        counts[key]=[]
        for ci,ch in enumerate(CHANNELS):
            hits=(mask[:,:,ci]&bit)!=0; n=int(np.count_nonzero(hits)); counts[key].append(n)
            if n:
                # First point in scan order, in original frame coordinates.
                iy,ix=divmod(int(np.argmax(hits)),hits.shape[1]); rows.append([f['id'],key,ch,n,x+ix,y+iy])
    return counts,rows


def check_border(im,f,base):
    if not f['check']: return None
    try:
        med,m=patch(im,f,f['check'],'check',True); delta=np.log10(med/base)
        bad=''.join(ch for ch,v in zip(CHANNELS,delta) if abs(v)>.045)
        return {**m,'delta_OD':delta.tolist(),'issue':f'border mismatch {bad}' if bad else ''}
    except ValueError as exc:
        return {'rect':f['check'],'issue':str(exc)}


def save_tiff(path,im,description):
    tifffile.imwrite(path,im,photometric='rgb',metadata=None,description=description,compression='deflate')


def matches_measurement(expected, stored):
    if isinstance(expected,dict):
        return isinstance(stored,dict) and expected.keys()==stored.keys() and all(
            matches_measurement(val,stored[key]) for key,val in expected.items())
    if isinstance(expected,list):
        return isinstance(stored,list) and len(expected)==len(stored) and all(
            matches_measurement(a,b) for a,b in zip(expected,stored))
    if type(expected) is float:
        # Last-bit differences in log10/percentile implementations are immaterial.
        if type(stored) is int:
            return expected==stored
        return type(stored) is float and math.isclose(expected,stored,rel_tol=2e-12,abs_tol=2e-14)
    return type(expected) is type(stored) and expected==stored


def verify_lock(path, recipe, *, measure_legacy):
    record=recipe['lock']
    if record is None:
        raise ValueError('Unsealed draft. Run lock after selecting the three samples.')
    require_fields(record, ('configuration','base','gain','measurements','pair_delta_OD'), 'Recipe.lock')
    if record['configuration']!=seal(recipe):
        raise ValueError('Unsealed draft or changed settings. Run lock again.')
    if 'record_sha256' in record:
        if record['record_sha256']!=calibration_digest(record):
            raise ValueError('Calibration record checksum mismatch. Restore an intact recipe or run lock to remeasure the samples.')
    elif measure_legacy:
        # Historical locks covered only the configuration. Read the reference
        # pixels before trusting base, gain or any of the saved measurements.
        recomputed=measure_calibration(path,recipe)
        for key, value in recomputed.items():
            if not matches_measurement(value, record[key]):
                raise ValueError(f'Legacy lock.{key} differs from the reference TIFF measurements. Run lock to remeasure.')
    else:
        return False
    return True


def load_locked(path):
    recipe=load(path)
    verify_lock(path,recipe,measure_legacy=True)
    return recipe


def write_portable(recipe,source,destination,staging):
    portable=copy.deepcopy(recipe)
    for item in portable['frames']:
        item['path']=os.path.relpath(source.parent/item['path'],destination)
    portable['lock']['configuration']=seal(portable)
    portable['lock']['record_sha256']=calibration_digest(portable['lock'])
    write_json(staging/'recipe.json',portable)


def export(args):
    r=load_locked(args.recipe); frozen=r['lock']; dest=args.output
    if dest.exists(): raise ValueError('Export destination already exists. Choose a new directory to preserve earlier proofs.')
    root=Path(tempfile.mkdtemp(prefix='.'+dest.name+'-',dir=dest.parent)); entries=[]; points=[]; cards=[]
    try:
        for f in r['frames']:
            trace = {'frame': f['id'], 'source': Path(f['path']).name, 'source_sha256': f['sha256'],
                     'crop_in_source': f['crop'], 'source_state': 'verified', 'observed_sha256': f['sha256']}
            try:
                im = pixels(args.recipe, f)
            except SourceReadError as exc:
                if not f['bypass']:
                    raise
                trace.update(source_state=exc.state, observed_sha256=exc.observed_sha256)
                issues = [f'Source {exc.state} / no pixel measurements']
                guidance = 'Restore indexed TIFF; set --bypass off, lock and export.'
                cards.append((None, f, 'BYPASS', issues, guidance))
                entries.append({**trace, 'status': 'BYPASS', 'issues': issues, 'guidance': guidance,
                                'diagnostic': str(exc), 'counts': None, 'border': None, 'positive': None, 'flags': None})
                continue
            border=check_border(im,f,np.asarray(frozen['base']))
            pos,mask=transform(im,f,r); counts,hits=metrics(mask,f); points.extend(hits); issues=[]; status='OK'
            if border and border['issue']: issues.append(border['issue']); status='CHECK'
            area=math.prod(mask.shape[:2])
            for kind in ['output_black','sensor_dark','sensor_light','above_base','output_white']:
                threshold=min(area,max(8, math.ceil(area*.05))) if kind=='output_black' else area*.001
                channels=''.join(c for c,v in zip(CHANNELS,counts[kind]) if v>=threshold and v)
                if channels:
                    issues.append(f'{kind} {channels}')
                    if kind in ['sensor_dark','sensor_light']: status='RESCAN'
                    elif status=='OK': status='CHECK'
            if f['bypass']: status='BYPASS'
            name=f['id']+'.tif'; file=None
            if not f['bypass']:
                file='positive-'+name
                save_tiff(root/file,pos,'Roll Base / display-referred proof / sRGB transfer only / source RGB primaries uncharacterized / RGB16')
            if mask.any(): save_tiff(root/('flags-'+name),mask,'Roll Base / channel bitset '+json.dumps(BITS))
            preview=Image.fromarray(((pos.astype('uint32')+128)//257).astype('uint8')); preview.thumbnail((410,264),Image.Resampling.LANCZOS)
            guidance='Check film base, crop and scan exposure' if any(i.startswith('output_black') for i in issues) else ''
            if not guidance and any(i.startswith('output_white') for i in issues):
                guidance='Try a wider density span with the trial command'
            cards.append((preview, f, status, issues, guidance)); entries.append({**trace,'status':status,'issues':issues,'guidance':guidance,'counts':counts,'border':border,'positive':file,'flags':('flags-'+name) if mask.any() else None})
        contact(root/'contact.jpg',cards)
        with (root/'locations.csv').open('w',newline='',encoding='utf8') as handle:
            writer=csv.writer(handle,lineterminator="\n"); writer.writerow(['frame','flag','channel','pixels','first_source_x','first_source_y']); writer.writerows(points)
        with (root/'rescan.csv').open('w',newline='',encoding='utf8') as handle:
            writer=csv.writer(handle,lineterminator="\n"); writer.writerow(['frame','file','decision','reason','guidance']); writer.writerows([[e['frame'],e['source'],e['status'],', '.join(e['issues']),e['guidance']] for e in entries if e['status']!='OK'])
        write_json(root/'report.json',{'flag_bits':BITS,'frames':entries})
        write_portable(r,args.recipe,dest,root)
        root.rename(dest)
    finally:
        if root.is_dir(): shutil.rmtree(root)
    print(f'{dest}/contact.jpg'); print('   '.join(e['frame']+' '+e['status'] for e in entries))


def contact(path,cards):
    cols=min(3,len(cards)); rows=math.ceil(len(cards)/cols); width=cols*440+32
    sheet=Image.new('RGB',(width,105+rows*352+30),'#ebe6d9'); d=ImageDraw.Draw(sheet)
    d.text((20,14),'ROLL BASE',font=font(18),fill='#375c51'); d.text((18,39),'Negative proof sheet',font=font(38),fill='#182622')
    d.text((width-18,19),f'{len(cards):02} FRAMES',font=font(15),fill='#375c51',anchor='ra')
    for i,(pic,f,status,issues,guidance) in enumerate(cards):
        x=16+(i%cols)*440; y=104+(i//cols)*352
        d.rectangle((x,y,x+426,y+269),fill='#172320')
        if pic is None:
            d.text((x+213,y+135),'Source unavailable',font=font(25),fill='#fff0c9',anchor='mm')
        else:
            sheet.paste(pic,(x+(426-pic.width)//2,y+(270-pic.height)//2))
        if status=='BYPASS': d.text((x+10,y+10),'BYPASSED PROOF',font=font(13),fill='#fff0c9',stroke_width=2,stroke_fill='#172320')
        d.text((x,y+279),f"{f['id']}  /  {Path(f['path']).name[:30]}",font=font(17),fill='#182622')
        tag={'OK':'#32614f','BYPASS':'#655768','RESCAN':'#9d3b28','CHECK':'#825717'}[status]
        d.text((x+426,y+279),status,font=font(17),fill=tag,anchor='ra')
        caption=', '.join(issues) if issues else 'Within inspection thresholds'
        if len(caption)>62: caption=caption[:59]+'...'
        d.text((x,y+305),caption,font=font(13),fill='#455149'); d.text((x,y+321),guidance,font=font(12),fill='#755629'); d.line((x,y+341,x+426,y+341),fill='#b2b4a3')
    d.text((18,sheet.height-27),'DISPLAY PROOF   /   See locations.csv for original scan coordinates.',font=font(13),fill='#455149'); sheet.save(path,quality=91,subsampling=0)


def candidate_span(crop,base,gain):
    # Rank in the 16-bit transmission histogram: darker input means higher OD.
    # At most floor(N * .0005) pixels per channel can exceed the chosen span.
    tail=math.floor(math.prod(crop.shape[:2])*.0005)
    spans=[]
    for ci in range(3):
        hist=np.bincount(crop[:,:,ci].ravel(),minlength=65536)
        code=int(np.searchsorted(np.cumsum(hist),tail+1))
        spans.append(float(density(code,base[ci])*gain[ci]))
    return max(.001,math.ceil(max(spans)*1000)/1000)


def proof_panel(pos,mask):
    image=Image.fromarray(((pos.astype('uint32')+128)//257).astype('uint8'))
    image.thumbnail((490,360),Image.Resampling.LANCZOS)
    overlay=Image.fromarray(((mask&BITS['output_white']).any(axis=2)*255).astype('uint8'))
    overlay=overlay.resize(image.size,Image.Resampling.BOX)
    tinted=Image.composite(Image.new('RGB',image.size,'#eb227b'),image,overlay)
    return tinted


def trial(args):
    recipe=load_locked(args.recipe); f=frame(recipe,args.id); dest=args.output
    if dest.exists(): raise ValueError('Trial output already exists. Choose a new directory.')
    if f['bypass']: raise ValueError('This frame is bypassed. Enable it and lock before proofing.')
    im=pixels(args.recipe,f); initial=f.get('span_OD',recipe['span_OD'])
    base=np.array(recipe['lock']['base']); gain=np.array(recipe['lock']['gain'])*f['gain']
    crop=im[region(f,f['crop'],'crop')]
    proposed=args.span
    if proposed is None:
        proposed=max(initial,candidate_span(crop,base,gain))
        if proposed==initial: raise ValueError('Current span already covers the 99.95% target. Use --span for a manual trial.')
    if not math.isfinite(proposed) or not 0<proposed<=6:
        raise ValueError('Trial span must be in (0, 6] OD. Inspect source exposure and calibration.')
    panels=[]; states={}
    for name,span in [('before',initial),('after',proposed)]:
        f['span_OD']=span
        pos,mask=transform(im,f,recipe); counts,_=metrics(mask,f)
        panels.append(proof_panel(pos,mask)); states[name]={'span_OD':span,'counts':counts}
    sheet=Image.new('RGB',(1040,510),'#eae6d9'); d=ImageDraw.Draw(sheet)
    d.text((20,12),f"FRAME {f['id']}   /   HIGHLIGHT TRIAL",fill='#285648',font=font(18))
    d.text((20,39),'Magenta marks density above the selected white point',fill='#23302a',font=font(23))
    for i,(name,pic) in enumerate(zip(['before','after'],panels)):
        x=20+510*i; st=states[name]
        d.rectangle((x,80,x+490,440),fill='#1e2825'); sheet.paste(pic,(x+(490-pic.width)//2,80+(360-pic.height)//2))
        d.text((x,447),f"{name.upper()}     {st['span_OD']:.3f} OD",fill='#213d30',font=font(18))
        d.text((x,475),'Clipped pixels   R / G / B    '+' / '.join(map(str,st['counts']['output_white'])),fill='#29392d',font=font(15))
    staging=Path(tempfile.mkdtemp(prefix='.'+dest.name+'-',dir=dest.parent))
    try:
        sheet.save(staging/'comparison.jpg',quality=93,subsampling=0)
        write_json(staging/'comparison.json',{'frame':f['id'],'crop':f['crop'],'pixels':math.prod(crop.shape[:2]),'method':'manual' if args.span is not None else '99.95% per-channel OD upper bound',**states})
        write_portable(recipe,args.recipe,dest,staging); staging.rename(dest)
    finally:
        if staging.exists(): shutil.rmtree(staging)
    print(f"{f['id']}   {initial:.3f} -> {proposed:.3f} OD. See {dest}/comparison.jpg; export {dest}/recipe.json to use the trial.")


def main():
    p=argparse.ArgumentParser(description=__doc__); subs=p.add_subparsers(dest='command',required=True)
    init=subs.add_parser('init',help='Index a roll of TIFF frames'); init.add_argument('folder',type=Path); init.add_argument('recipe',type=Path); init.add_argument('--linear',action='store_true',required=True,help='Confirm input is linear-light RGB.'); init.set_defaults(run=initialize)
    for cmd,fn,helptext in [('list',None,'List indexed frames'),('map',make_map,'Draw original-coordinate reference map'),('set',edit,'Change samples, crop or exceptions'),('lock',lock,'Validate both film bases and compute gains'),('trial',trial,'Proof a frame-specific highlight adjustment'),('export',export,'Publish positives, proof sheet and diagnostics')]:
        a=subs.add_parser(cmd,help=helptext); a.add_argument('recipe',type=Path); a.set_defaults(run=fn)
        if cmd in ['map','set','trial']: a.add_argument('id')
        if cmd in ['map','export','trial']: a.add_argument('output',type=Path)
        if cmd=='trial': a.add_argument('--span',type=float,help='Try a specific density span; default measures the crop.')
        if cmd=='set':
            a.add_argument('--shared-span',action='store_true',help='Restore the shared roll span for this frame.')
            for key in ['base-a','base-b','neutral','check','crop']: a.add_argument('--'+key,type=int,nargs=4,metavar=('X','Y','W','H'))
            a.add_argument('--gain',type=float,nargs=3,metavar=('R','G','B')); a.add_argument('--span',type=float,help='Common white density in OD'); a.add_argument('--bypass',choices=['on','off']); a.add_argument('--clear-check',action='store_true')
    args=p.parse_args()
    try:
        if args.command=='list':
            r=load(args.recipe)
            if r['lock'] is None:
                print('DRAFT')
            elif verify_lock(args.recipe,r,measure_legacy=False):
                print('LOCKED')
            else:
                print('LEGACY LOCK / unverified: export or trial verifies calibration against the reference TIFFs.')
            for f in r['frames']: print(f['id'],str(f['size']),f['path'],'BYPASS' if f['bypass'] else '')
        else: args.run(args)
    except (ValueError,OSError,RuntimeError,KeyError,TypeError,IndexError) as exc:
        p.exit(2,'Roll Base: '+str(exc)+'\n')

if __name__=='__main__': main()
