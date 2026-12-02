"""Independent scalar readback of saved PNGs, CSV counts and statistics."""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from PIL import Image
from contracts import validate_png, validate_settings


def luminance(v):
    s=v/255
    return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4


def srgb(v):
    s=12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055
    return min(255,max(0,math.floor(s*255+.5)))


def require(ok,message):
    if not ok:
        raise ValueError(message)


def pixels(path,mode,size):
    with Image.open(path) as im:
        validate_png(path,im,mode)
        require(im.size==size,f'{path}: wrong dimensions')
        raw=im.tobytes()
        return list(raw) if mode=='L' else list(zip(raw[0::3],raw[1::3],raw[2::3]))


def verify(project,output):
    with Image.open(project/'red.png') as im:
        size=im.size
    settings=json.loads((project/'folio.json').read_text())
    report=json.loads((output/'report.json').read_text())
    validate_settings(settings)
    validate_settings(report['profile'])
    require(settings==report['profile'] and list(size)==report['dimensions'],'report metadata')
    src=[pixels(project/f'{v}.png','L',size) for v in ('red','cyan')]
    counts=Counter(zip(*src))
    require(len(counts)==report['unique_pairs'],'unique pair count')
    rgb=pixels(output/'composite.png','RGB',size)
    with (output/'pairs.csv').open() as csvfile:
        entries={}
        for row in csv.DictReader(csvfile):
            key=tuple(int(row[k]) for k in ('red_input','cyan_input'))
            require(key not in entries and int(row['pixels'])==counts[key],f'pair {key}: count')
            code=tuple(int(row[c]) for c in 'RGB')
            require(all(a<=x<=b for a,x,b in zip(settings['rgb_low'],code,settings['rgb_high'])),
                    f'RGB outside selected gamut: {code}')
            entries[key]=(code,row)
    require(entries.keys()==counts.keys(),'CSV keys')
    require(all(rgb[i]==entries[k][0] for i,k in enumerate(zip(*src))),'composite differs from pair CSV')
    for j,view in enumerate(('red','cyan')):
        proof=pixels(output/f'{view}-proof.png','L',size)
        heat=pixels(output/f'{view}-error.png','RGB',size)
        proof_code={}
        error_code={}
        errors={}
        for k,(code,row) in entries.items():
            response=sum(luminance(x)*m for x,m in zip(code,settings['matrix'][j]))
            e=response-luminance(k[j])
            require(abs(e-float(row[f'{view}_residual']))<1e-12,f'{k}: signed residual')
            proof_code[k]=srgb(response)
            mag=min(1,abs(e)/.15)
            ink=(251,96,66) if e>=0 else (38,207,202)
            error_code[k]=tuple(math.floor(c*(1-mag)+q*mag+.5) for c,q in zip((28,31,41),ink))
            errors[k]=abs(e)
        require(all(proof[i]==proof_code[k] and heat[i]==error_code[k]
                    for i,k in enumerate(zip(*src))),f'{view}: proof or heatmap mismatch')
        n=sum(counts.values())
        metrics=dict(mae=sum(errors[k]*c for k,c in counts.items())/n,
                     rmse=math.sqrt(sum(errors[k]**2*c for k,c in counts.items())/n),
                     max_abs=max(errors.values()),
                     fraction_over_002=sum(c for k,c in counts.items() if errors[k]>.02)/n)
        for name,value in metrics.items():
            require(abs(value-report['views'][view][name])<1e-12,f'{view}: report {name}')
    return dict(project=project.name,pixels=size[0]*size[1],pairs=len(counts),checked_views=2)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(verify(args.project,args.output),indent=2))
    except (OSError,ValueError,KeyError,TypeError,Image.DecompressionBombError) as error:
        parser.exit(2,f'Invalid proof: {error}\n')
