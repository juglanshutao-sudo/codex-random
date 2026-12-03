#!/usr/bin/env python3
"""Compare initial/end tracks with tracks calibrated from published raw contacts."""
import argparse
import copy
import csv
import json
import math
from pathlib import Path

from chords import PARAMS, assess, load_event, models_in_grid, need, point, utc


def alternatives(raw, contacts):
    """Contact calibrations use raw UTC. Known camera corrections apply downstream."""
    axes, original, epoch = load_event(raw)
    local = copy.deepcopy(original)
    positive_ids = {s['id'] for s in original if s['kind']=='positive'}
    need(set(contacts)==positive_ids, 'contact calibration must cover every positive record exactly once')
    residuals = []
    for old, new in zip(original,local):
        if old['kind']!='positive':
            continue
        row = contacts[old['id']]
        t0,t1 = [(utc(t)-epoch).total_seconds() for t in old['raw']]
        published = [[float(row[f'{key}_{axis}']) for axis in ('f','g')] for key in ('ingress','egress')]
        v = [(b-a)/(t1-t0) for a,b in zip(*published)]
        need(all(math.isfinite(x) for x in v) and math.hypot(*v)>0, 'invalid contact calibration')
        new['v'] = v
        new['p'] = [a-t0*b for a,b in zip(published[0],v)]
        vx,vy = old['v']
        norm = math.hypot(vx,vy)
        for label,t,pub in zip(('ingress','egress'),(t0,t1),published):
            df,dg = [a-b for a,b in zip(point(old,t),pub)]
            residuals.append((old['id'],label,df,dg,(df*vx+dg*vy)/norm,(-df*vy+dg*vx)/norm))
    return axes,original,local,residuals


def decision(stations, model):
    failures = [(s,reason) for s in stations if (reason:=assess(s,model))]
    return (not failures, not any(s['kind']=='positive' for s,_ in failures),
            ' | '.join(f"{s['id']}: {reason}" for s,reason in failures))


def compare(raw, contacts, out, scales):
    axes,original,local,residuals = alternatives(raw,contacts)
    out.mkdir(parents=True,exist_ok=True)
    with (out/'track-differences.tsv').open('w',newline='') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(('station','raw_contact','long_minus_local_f_km','long_minus_local_g_km',
                    'along_long_track_km','left_of_long_track_km'))
        w.writerows(residuals)
    summary={}
    with (out/'membership.tsv').open('w',newline='') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(('error_multiplier',*PARAMS,'membership','long_exclusion','local_exclusion'))
        for scale in scales:
            need(math.isfinite(scale) and scale>=0, 'error multiplier must be finite and nonnegative')
            for s in original+local:
                if s['kind']=='positive':
                    s['err']=[scale*float(contacts[s['id']][k+'_err_s']) for k in ('ingress','egress')]
                    need(all(math.isfinite(e) and e>=0 for e in s['err']), 'invalid published uncertainty')
            result=dict(long_positive=0,local_positive=0,long_allowed=0,local_allowed=0,
                        both=0,long_only=0,local_only=0,neither=0)
            for model in models_in_grid(axes):
                a,ap,why_a=decision(original,model)
                b,bp,why_b=decision(local,model)
                result['long_positive']+=ap
                result['local_positive']+=bp
                result['long_allowed']+=a
                result['local_allowed']+=b
                label=('both' if b else 'long_only') if a else ('local_only' if b else 'neither')
                result[label]+=1
                if a or b:
                    w.writerow((scale,*model,label,why_a,why_b))
            summary[str(scale)]=result
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('event',type=Path)
    p.add_argument('contacts',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--scales',type=float,nargs='+',default=[1,3])
    args=p.parse_args()
    try:
        with args.contacts.open() as f:
            rows=list(csv.DictReader(f))
        contacts={r['station']:r for r in rows}
        need(len(contacts)==len(rows),'duplicate calibration station')
        result=compare(json.loads(args.event.read_text()),contacts,args.output,args.scales)
    except (ValueError,KeyError,TypeError,OSError) as err:
        p.exit(2,f'invalid projection comparison: {err}\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
