#!/usr/bin/env python3
"""Profile shared timing corrections over closed prior intervals, with exact exposure gaps."""
import argparse
import bisect
import json
from pathlib import Path

from chords import PARAMS, assess, crossing, dec, contact_delta, exposure_delta, load_event, models_in_grid, need, pair


def remaining(lo, hi, exclusions):
    """Subtract closed intervals from [lo,hi], preserving open ends and singleton solutions."""
    if lo>hi:
        return []
    result=[]
    cursor=lo
    left_closed=True
    for a,b in sorted(exclusions):
        a,b=max(a,lo),min(b,hi)
        if b<cursor or a>b:
            continue
        if a>cursor:
            result.append([cursor,a,left_closed,False])
        cursor=max(cursor,b)
        left_closed=False
    if cursor<hi or (cursor==hi and left_closed):
        result.append([cursor,hi,left_closed,True])
    return result


def group_profile(stations, model, prior):
    prior=tuple(map(dec,prior))
    lo,hi=prior
    bounds=[]
    forbidden=[]
    for s in stations:
        times=crossing(s,model)
        if s['kind']=='positive':
            if times is None:
                return dict(allowed=[],reason=f"{s['id']}: no positive crossing",contacts=bounds,frames=[])
            for label,t,obs,err in zip(('ingress','egress'),times,s['obs'],s['err']):
                a,b=contact_delta(t,obs,err)
                bounds.append([s['id'],label,a,b])
                lo,hi=max(lo,a),min(hi,b)
        elif times:
            left,right=times
            q=dec(s['threshold'])
            if right-left<q:
                continue
            # Any feasible shift stays within the prior, so skip distant frames.
            first=bisect.bisect_left(s['ends'],left-prior[1])
            for idx in range(first,len(s['frames'])):
                a,b=s['frames'][idx]
                if dec(a)>right-prior[0]:
                    break
                blocked=exposure_delta(left,right,a,b,q)
                if blocked is None:
                    continue
                start,end=blocked
                if max(start,prior[0])<=min(end,prior[1]):
                    forbidden.append([s['id'],idx+1,start,end])
    allowed=remaining(lo,hi,[(a,b) for _,_,a,b in forbidden])
    reason='' if allowed else ('incompatible contact intervals' if lo>hi else 'covered by live frames')
    return dict(allowed=allowed,reason=reason,contacts=bounds,frames=forbidden)


def load_groups(config, stations):
    by_id={s['id']:s for s in stations}
    used=set()
    groups={}
    for group in config['groups']:
        key=group['clock']
        need(isinstance(key,str) and key.strip() and key not in groups,'clock IDs must be unique')
        ids=group['records']
        need(isinstance(ids,list) and ids and all(isinstance(x,str) and x in by_id for x in ids),
             'unknown or empty clock record list')
        need(len(ids)==len(set(ids)) and not used.intersection(ids),'record assigned to clock twice')
        prior=pair(group['delta_s'])
        need(prior[0]<=prior[1],'reversed clock prior')
        groups[key]=(prior,[by_id[i] for i in ids])
        used.update(ids)
    need(groups,'no clock groups')
    return groups,[s for s in stations if s['id'] not in used]


def profile(raw, config, out):
    axes,stations,_=load_event(raw)
    groups,fixed=load_groups(config,stations)
    out.mkdir(parents=True,exist_ok=True)
    counts=dict(total=0,fixed_station_compatible=0,original_allowed=0,possible=0,all_offsets=0)
    with (out/'clock-models.jsonl').open('w') as out_rows:
        for model in models_in_grid(axes):
            counts['total']+=1
            if any(assess(s,model) for s in fixed):
                continue
            counts['fixed_station_compatible']+=1
            baseline=all(not assess(s,model) for _,ss in groups.values() for s in ss)
            profiles={k:group_profile(ss,model,prior) for k,(prior,ss) in groups.items()}
            possible=all(g['allowed'] for g in profiles.values())
            universal=all(g['allowed']==[[*map(dec,groups[k][0]),True,True]] for k,g in profiles.items())
            counts['original_allowed']+=int(baseline)
            counts['possible']+=int(possible)
            counts['all_offsets']+=int(universal)
            row=dict(model=dict(zip(PARAMS,model)),zero_extra_correction=baseline,possible=possible,
                     all_offsets=universal,clocks=profiles)
            out_rows.write(json.dumps(row,ensure_ascii=False,separators=(',',':'),default=float)+'\n')
    (out/'clock-summary.json').write_text(json.dumps(dict(event=raw['event'],groups=config['groups'],**counts),
                                                   indent=2,ensure_ascii=False)+'\n')
    return counts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('event',type=Path)
    p.add_argument('clocks',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    try:
        result=profile(json.loads(args.event.read_text()),json.loads(args.clocks.read_text()),args.out)
    except (ValueError,OSError,TypeError,KeyError) as err:
        p.exit(2,f'invalid clock analysis: {err}\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
