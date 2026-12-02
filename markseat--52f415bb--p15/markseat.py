"""Train → inspect the proof sheet → record explicit decisions → compile and reopen."""
import argparse
import contextlib
import gzip
import json
import os
import shutil
import tempfile
import unicodedata
from html import escape
from pathlib import Path

import numpy as np
import triage
from fontTools import __version__ as fonttools_version
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont, TTLibError

from fontio_local import build_proof, coords, describe, digest, latin_codepoints, mark_table, shape
from markseat_model import collect, evaluate, fit, predict, split


def write_json(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


@contextlib.contextmanager
def fresh_dir(path):
    path=Path(path)
    if path.exists():
        raise ValueError('choose a new output directory: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(dir=path.parent,prefix='.'+path.name+'-'))
    try:
        yield temp
        os.rename(temp,path)
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def mark_ligatures(font,rows):
    cmap=latin_codepoints(font)
    for row in rows:
        row['ligature']='LIGATURE' in unicodedata.name(chr(cmap[row['glyph']]),'')


def write_audit(folder,name,model,rows,tolerance):
    summary,raw=triage.audit(model,rows,model['upm'],tolerance)
    summary['sensitivity_at_0_08_em']=triage.audit(model,rows,model['upm'],.08)[0]
    write_json(folder/(name+'-summary.json'),summary)
    write_json(folder/(name+'-rows.json'),raw)


def train(source,out,stress=None,review_tolerance=None):
    font=TTFont(source)
    info=mark_table(font)
    rows=collect(font,info)
    tr,te,groups=split(rows)
    if review_tolerance is not None:
        mark_ligatures(font,rows)
        tr,cal=triage.partition(tr)
    model=fit(tr)
    evaluation, raw=evaluate(model,te)
    evaluation.update(training=len(tr),groups=groups,unique_training=model['unique_training'],training_groups=len({r['split_group'] for r in tr}),
                      test_groups=len({r['split_group'] for r in te}),feature_overlap=len({r['fp'] for r in tr}&{r['fp'] for r in te}))
    if review_tolerance is None:
        model=fit(rows)
    else:
        model['review_policy'],cal_raw=triage.calibrate(model,cal,font['head'].unitsPerEm,review_tolerance)
    model.update(source_sha256=digest(source),schema=1,upm=font['head'].unitsPerEm,
                 fonttools=fonttools_version,mark_lookup={k:v for k,v in info.items() if k!='bases'})
    with fresh_dir(out) as folder:
        write_json(folder/'heldout.json',raw)
        write_json(folder/'evaluation.json',evaluation)
        (folder/'model.json.gz').write_bytes(gzip.compress(json.dumps(model,separators=(',',':')).encode(),mtime=0))
        if review_tolerance is not None:
            write_json(folder/'calibration.json',cal_raw)
            write_json(folder/'policy.json',model['review_policy'])
            write_audit(folder,'priority-heldout',model,te,review_tolerance)
        if stress:
            other=TTFont(stress)
            if other['head'].unitsPerEm!=model['upm']:
                raise ValueError('cross-style test needs identical UPM')
            tests=collect(other,mark_table(other))
            if review_tolerance is not None:
                mark_ligatures(other,tests)
                write_audit(folder,'priority-style',model,tests,review_tolerance)
            sm,sr=evaluate(model,tests)
            sm.update(source_sha256=digest(stress),condition='cross-font; shared character identities allowed')
            write_json(folder/'style-summary.json',sm)
            write_json(folder/'style-rows.json',sr)
    return evaluation


def plot_sheet(font, info, rows):
    glyphset=font.getGlyphSet()
    def path(name):
        pen=SVGPathPen(glyphset)
        glyphset[name].draw(pen)
        return escape(pen.getCommands(),quote=True)
    height=64+len(rows)*202
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" width="900" height="{height}">',
           '<style>text{font:16px sans-serif;fill:#24383b}.line{stroke:#a3aeae;stroke-width:1}</style>',
           '<rect width="100%" height="100%" fill="#fffdf6"/>',
           '<text x="25" y="32">Markseat / Baseline · Model · Nearest labeled outline</text>']
    for i,row in enumerate(rows):
        top=60+i*202
        ref=row['reference']
        panels=[(row['glyph'],row['baseline'],'Geometry'),(row['glyph'],row['suggested'],'Model'),(ref['glyph'],ref['target'],'Reference')]
        parts.append(f'<path class="line" d="M 20 {top} H 880"/>')
        for j,(glyph,point,title) in enumerate(panels):
            x0=24+j*292
            px,py=point
            mx,my=info['mark_anchor']
            # Each panel has an explicit local viewBox, accommodating real outline extents.
            p=path(glyph); m=path(info['mark'])
            baseg=font['glyf'][glyph]; mg=font['glyf'][info['mark']]
            lowx=min(baseg.xMin,mg.xMin+px-mx,px); highx=max(baseg.xMax,mg.xMax+px-mx,px)
            lowy=min(baseg.yMin,mg.yMin+py-my,py); highy=max(baseg.yMax,mg.yMax+py-my,py)
            pad=45
            parts.append(f'<text x="{x0}" y="{top+23}">{title} / {escape(glyph)}</text>'
                         f'<svg x="{x0}" y="{top+31}" width="250" height="129" viewBox="{lowx-pad} {-highy-pad} {highx-lowx+2*pad} {highy-lowy+2*pad}">'
                         f'<g transform="scale(1,-1)"><path d="{p}" fill="#20383b"/><path d="{m}" transform="translate({px-mx},{py-my})" fill="#a13e19"/>'
                         f'<circle cx="{px}" cy="{py}" r="12" fill="#13876c"/></g></svg>'
                         f'<text x="{x0}" y="{top+183}">({px}, {py})</text>')
    return '\n'.join(parts+['</svg>'])


def suggest(source,model_path,names,out):
    model=json.loads(gzip.decompress(Path(model_path).read_bytes()))
    if model['source_sha256']!=digest(source) or model['schema']!=1:
        raise ValueError('model/source fingerprint or schema mismatch; retrain')
    font=TTFont(source)
    info=mark_table(font)
    refs=model['refs']
    all_x=np.asarray([r['X'] for r in refs])
    scale=np.maximum(1,all_x.std(axis=0))
    reverse=latin_codepoints(font)
    if len(names)!=len(set(names)):
        raise ValueError('duplicate target')
    rows=[]
    for name in names:
        feats,base,fp=describe(font,name)
        codepoint=reverse.get(name)
        if codepoint is None:
            raise ValueError('target requires a Latin Unicode mapping: '+name)
        if name in info['bases']:
            raise ValueError('glyph already has a source anchor: '+name)
        scores=np.linalg.norm((all_x-feats)/scale,axis=1)
        ref=refs[int(np.argmin(scores))]
        warnings=[]
        if ((feats<all_x.min(axis=0))|(feats>all_x.max(axis=0))).any():
            warnings.append('outside training feature range')
        if '_' in name or 'LIGATURE' in unicodedata.name(chr(codepoint),''):
            warnings.append('ligature: inspect multiple visual centers')
        predicted=np.rint(predict(model,feats,base)).astype(int).tolist()
        rows.append(dict(glyph=name,codepoint=f'U+{codepoint:04X}',baseline=np.rint(base).astype(int).tolist(),
                         suggested=coords(predicted),suggested_em=[v/model['upm'] for v in predicted],
                         reference={k:ref[k] for k in ['glyph','target']},warnings=warnings))
        if 'review_policy' in model:
            distance=float(np.linalg.norm(np.array(predicted)-np.rint(base)))/model['upm']
            rows[-1]['priority']=triage.decision(model['review_policy'],distance,feats,name,
                ligature='LIGATURE' in unicodedata.name(chr(codepoint),''))
    proposal=dict(source_sha256=digest(source),model_sha256=digest(model_path),upm=model['upm'],
                  lookup=model['mark_lookup'],training_count=len(refs),rows=rows)
    with fresh_dir(out) as folder:
        write_json(folder/'proposal.json',proposal)
        write_json(folder/'decisions.json',dict(proposal_sha256=digest(folder/'proposal.json'),
            decisions=[dict(glyph=r['glyph'],action='skip') for r in rows]))
        if 'review_policy' in model:
            order=sorted(rows,key=lambda r:(not r['priority']['review_first'],
                -(r['priority']['tail_em'] if r['priority']['tail_em'] is not None else float('inf')),
                -r['priority']['disagreement_em'],r['glyph']))
            write_json(folder/'review-queue.json',[dict(glyph=r['glyph'],**r['priority']) for r in order])
        (folder/'sheet.svg').write_text(plot_sheet(font,info,rows))
    return rows


def publish(source,proposal_path,decisions_path,out):
    proposal=read(proposal_path)
    decisions=read(decisions_path)
    if digest(source)!=proposal['source_sha256'] or digest(proposal_path)!=decisions['proposal_sha256']:
        raise ValueError('proposal, source or decision fingerprint mismatch')
    info=mark_table(TTFont(source))
    rows={r['glyph']:r for r in proposal['rows']}
    chosen={}
    seen=set()
    for d in decisions['decisions']:
        g,act=d['glyph'],d['action']
        if g not in rows or g in seen:
            raise ValueError('unknown or repeated decision: '+g)
        seen.add(g)
        if act=='skip':
            continue
        if act=='correct':
            chosen[g]=coords(d.get('xy'))
        elif act=='accept':
            chosen[g]=coords(rows[g]['suggested'])
        elif act=='recommended':
            priority=rows[g].get('priority')
            if priority is None or priority['review_first']:
                raise ValueError('this glyph requires an explicit model, geometry or corrected coordinate: '+g)
            field={'geometry':'baseline','model':'suggested'}[priority['method']]
            chosen[g]=coords(rows[g][field])
        elif act=='geometry':
            chosen[g]=coords(rows[g]['baseline'])
        else:
            raise ValueError('unknown action: '+str(act))
    if set(rows)!=seen or not chosen:
        raise ValueError('record a decision for every glyph and accept at least one')
    with fresh_dir(out) as folder:
        checks=build_proof(source,info,chosen,folder)
        report=dict(source_sha256=digest(source),model_sha256=proposal['model_sha256'],
                    proof_sha256=digest(folder/'proof.ttf'),proposal_sha256=digest(proposal_path),decisions=decisions['decisions'],checks=checks)
        write_json(folder/'receipt.json',report)
    return checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sp=parser.add_subparsers(dest='cmd',required=True)
    p=sp.add_parser('train')
    p.add_argument('font');p.add_argument('out');p.add_argument('--stress-font');p.add_argument('--review-tolerance-em',type=float)
    p=sp.add_parser('suggest')
    p.add_argument('font');p.add_argument('model');p.add_argument('out');p.add_argument('glyphs',nargs='+')
    p=sp.add_parser('publish')
    p.add_argument('font');p.add_argument('proposal');p.add_argument('decisions');p.add_argument('out')
    a=parser.parse_args()
    try:
        if a.cmd=='train':
            result=train(a.font,a.out,a.stress_font,a.review_tolerance_em)
        elif a.cmd=='suggest':
            result=suggest(a.font,a.model,a.glyphs,a.out)
        else:
            result=publish(a.font,a.proposal,a.decisions,a.out)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,TypeError,TTLibError) as exc:
        parser.exit(2,'markseat: '+str(exc)+'\n')

if __name__=='__main__':
    main()
