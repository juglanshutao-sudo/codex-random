"""Print one original score as a paper edition and a source-layer key."""
import argparse
import json
import math
from pathlib import Path
import re
from xml.sax.saxutils import escape

from paper import unfold
from witness import witness_svg

from letterpress import SERIF, SANS, MONO, label, mix, path, text


def validate(score):
    if not isinstance(score, dict):
        raise ValueError('score must be an object')
    for name, limit in (('title',28), ('caption',74), ('number',6)):
        item = score.get(name)
        if not isinstance(item, str) or not 0 < len(item) <= limit or any(ord(c)<32 for c in item):
            raise ValueError(f'{name} must be 1–{limit} printable characters')
    if not isinstance(score.get('palette'), dict):
        raise ValueError('palette must be an object')
    for key in ('paper','light','mount','type','back','heart','rim'):
        if not re.fullmatch(r'#[\da-fA-F]{6}', str(score.get('palette',{}).get(key,''))):
            raise ValueError(f'palette requires a six-digit hex color for {key}')
    def numbers(values):
        return all(type(n) in (int,float) and abs(n)<=1000 and math.isfinite(n) for n in values)
    folds, punches = score.get('folds'), score.get('punches')
    if not isinstance(folds, list) or len(folds) > 7:
        raise ValueError('use a list of up to seven folds')
    for f in folds:
        if not isinstance(f,list) or len(f)!=2 or not numbers(f):
            raise ValueError('fold must be [normal angle, offset]')
    if not isinstance(punches,list) or not 1 <= len(punches) <= 96:
        raise ValueError('use one to 96 punches')
    for i, p in enumerate(punches, 1):
        if (not isinstance(p,list) or len(p)!=6 or p[0] not in ('lens','oval','diamond','nib')
                or not numbers(p[1:]) or min(p[3:5]) <= 0):
            raise ValueError(f'invalid punch {i}')


def svg(score, stages, pieces, key=False):
    ink = score['palette']
    typ, mount = ink['type'], ink['mount']
    faces = stages[-1]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="200mm" height="252mm" viewBox="0 0 800 1008" role="img">',
        '<title>'+escape(score['title'] + (' · Source key' if key else ' · Carbon Rosette'))+'</title>',
        '<desc>'+escape(score['caption'])+'</desc>',
        f'<rect width="800" height="1008" fill="{mount}"/>',
        f'<g fill="{typ}">',
        label(54,45,'CARBON ROSETTE  /  FOLDED PAPER'),
        label(746,45,'PLATE '+score['number']+('b' if key else 'a'),'text-anchor="end"'),
        '<path d="M54 63H746" stroke="currentColor"/>',
        text(51,144,'Source key' if key else score['title'],72,SERIF,'font-style="italic" letter-spacing="-3"'),
        label(746,140,score['title'].upper() if key else 'UNFOLDED IMPRESSION','text-anchor="end"'),
        '</g>',
        '<g transform="translate(400 523) scale(3.46 -3.46)">',
    ]
    if key:
        for i, f in enumerate(faces):
            color = mix(mount, ink['back'], .14 + .42*(i%3)/2)
            parts.append(f'<path d="{path(f.source(f.poly))}" fill="{color}" stroke="{typ}" stroke-width=".22"/>')
        for p in pieces:
            parts.append(f'<path d="{path(p["source"])}" fill="{typ}"><title>P{p["punch"]:02d} · {p["layer"]}</title></path>')
        # Each layer gets a label near its interior, with a mounting patch.
        for face in faces:
            poly = face.source(face.poly)
            cx = sum(x for x,y in poly)/len(poly)
            cy = sum(y for x,y in poly)/len(poly)
            parts.append(f'<g transform="translate({cx:.3f} {cy:.3f}) scale(1 -1)"><rect x="-5.5" y="-2.5" width="11" height="5" fill="{mount}"/>')
            parts.append(text(0,1,face.history or '–',3.2,MONO,'text-anchor="middle"')+'</g>')
    else:
        parts.extend(['<defs><radialGradient id="under"><stop stop-color="'+ink['heart']+'"/>',
                      '<stop offset=".66" stop-color="'+ink['back']+'"/>',
                      '<stop offset="1" stop-color="'+ink['rim']+'"/></radialGradient>',
                      '<mask id="pierced" maskUnits="userSpaceOnUse" x="-101" y="-101" width="202" height="202">',
                      '<rect x="-100" y="-100" width="200" height="200" fill="white"/>'])
        for p in pieces:
            parts.append(f'<path d="{path(p["source"])}" fill="black"/>')
        parts.extend(['</mask></defs>','<rect x="-100" y="-100" width="200" height="200" fill="url(#under)"/>',
                     '<g mask="url(#pierced)">',
                     f'<rect x="-100" y="-100" width="200" height="200" fill="{ink["paper"]}"/>'])
        for f in faces:
            parity = f.history.count('1')%2
            color = mix(ink['paper'],ink['light'], .32 if parity else .02)
            parts.append(f'<path d="{path(f.source(f.poly))}" fill="{color}" stroke="{color}" stroke-width=".06"/>')
        parts.append('</g>')
    parts.extend(['</g>',f'<g fill="{typ}">'])
    parts.append(text(54,911,'Read the layers' if key else 'The impression',25,SERIF,'font-style="italic"'))
    parts.append(text(54,939,'Digits follow the folds. 0 stays, 1 turns over.' if key else score['caption'],17,SANS))
    parts.append('<path d="M54 960H746" stroke="currentColor" stroke-width=".8"/>')
    parts.extend([label(54,984,f'{len(score["folds"]):02d} FOLDS'),
                  label(278,984,f'{len(score["punches"]):02d} PUNCHES','text-anchor="middle"'),
                  label(496,984,f'{len(faces):02d} FACES','text-anchor="middle"'),
                  label(746,984,f'{len(pieces):03d} CUT FRAGMENTS','text-anchor="end"'),
                  '</g></svg>'])
    return '\n'.join(parts)+'\n'


def generate(score, out, follow=None):
    validate(score)
    if follow is None:
        follow = score.get('follow', 1)
    if type(follow) is not int or not 1 <= follow <= len(score['punches']):
        raise ValueError('follow must identify a punch, numbered from one')
    stages,pieces = unfold(score)
    data = {'title':score['title'], 'units':'sheet spans -100 to 100; y increases upward',
            'folds':score['folds'], 'punches':score['punches'],
            'faces':[{ 'layer':f.history or '-', 'folded':f.poly, 'source':f.source(f.poly)} for f in stages[-1]],
            'follow':follow, 'fragments':pieces}
    def rounded(value):
        if isinstance(value, float): return round(value,6)
        if isinstance(value,(tuple,list)): return [rounded(v) for v in value]
        if isinstance(value,dict): return {k:rounded(v) for k,v in value.items()}
        return value
    files = {'print.svg':svg(score,stages,pieces), 'key.svg':svg(score,stages,pieces,True),
             'witness.svg':witness_svg(score,stages,pieces,follow),
             'trace.json':json.dumps(rounded(data),separators=(',',':'),allow_nan=False)+'\n'}
    out.mkdir(parents=True,exist_ok=True)
    for name,contents in files.items():
        (out/name).write_text(contents, encoding='utf-8')
    return len(stages[-1]),len(pieces)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('score',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--follow',type=int,metavar='N',help='show punch N on the witness plate (one-based)')
    args=parser.parse_args()
    try:
        score=json.loads(args.score.read_text(encoding='utf-8'))
        faces,cuts=generate(score,args.output,args.follow)
    except (OSError,ValueError) as error:
        parser.exit(2,f'press: {error}\n')
    print(f'{score["title"]} · {faces} faces · {cuts} cut fragments → {args.output}')


if __name__=='__main__':
    main()
