"""Budgeted multi-goal inverse editing with replayable source paths."""
import argparse
from collections import Counter
import json
from pathlib import Path

from paths import digest, load_source, materialize, save_new, target
from retrace import Problem, coord, parse, require, run, solve


def search(source, wants, pins, depth, budget, keep):
    require(1 <= depth <= 4 and 1 <= budget <= 256 and 1 <= keep <= 32,
            'depth 1..4, budget 1..256, keep 1..32')
    require(1 <= len(wants) <= 10 and len(pins)<=64, 'expected 1..10 goals and up to 64 pins')
    original=parse(source)
    before,_=run(original)
    fixed={coord(original,token) for token in pins}
    goals={}
    for text in wants:
        xy,ink=target(original,text)
        require(xy not in goals or goals[xy]==ink,'contradictory targets')
        goals[xy]=ink
    counters=Counter(anchor_expansions=0,primitive_proposals=0,eligible_moves=0,
                     depth_leaves=0,solutions=0)
    winners=[]
    sources=set()
    truncated=False

    def visit(program,frame,history,lines):
        nonlocal truncated
        satisfied={xy for xy,ink in goals.items() if frame[xy[1]][xy[0]]==ink}
        if len(satisfied)==len(goals):
            counters['solutions']+=1
            stamp=digest(program)
            sources.add(stamp)
            collateral=sum((x,y) not in goals and val!=before[y][x]
                           for y,row in enumerate(frame) for x,val in enumerate(row))
            candidate=dict(steps=history,source_lines=lines,collateral=collateral,
                           source_sha256=stamp,after=frame)
            winners.append(candidate)
            winners.sort(key=lambda a:(a['source_lines'],a['collateral'],len(a['steps']),
                                       [(s['want'],s['pick']) for s in a['steps']]))
            del winners[keep:]
            return
        if len(history)==depth:
            counters['depth_leaves']+=1
            return
        p=parse(program)
        for xy,ink in goals.items():
            if xy in satisfied:
                continue
            if counters['anchor_expansions']>=budget:
                truncated=True
                return
            counters['anchor_expansions']+=1
            report=solve(p,[(xy,ink)],sorted(fixed|satisfied))
            counters['primitive_proposals']+=report['enumerated']
            counters['eligible_moves']+=len(report['candidates'])
            for c in report['candidates']:
                step=dict(want=f'{xy[0]},{xy[1]}={ink}',pick=c['id'])
                visit(c['source'],c['after'],history+[step],lines+c['source_lines'])
                if truncated:
                    return

    visit(source,before,[],0)
    return dict(scope='goal-directed monotone source edits',depth=depth,budget=budget,
                stop='budget' if truncated else 'domain_complete_within_depth',
                counters=dict(counters),distinct_final_sources=len(sources),
                kept=len(winners),paths=winners)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('--want',action='append',required=True)
    parser.add_argument('--pin',action='append',default=[])
    parser.add_argument('--depth',type=int,default=2);parser.add_argument('--budget',type=int,default=64)
    parser.add_argument('--keep',type=int,default=8)
    parser.add_argument('--pick',type=int,metavar='RANK');parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    try:
        require((args.pick is None)==(args.out is None),'--pick and --out must be used together')
        source=load_source(args.source)
        result=search(source,args.want,args.pin,args.depth,args.budget,args.keep)
        if args.pick is not None:
            require(1<=args.pick<=result['kept'],'selected path unavailable')
            path=result['paths'][args.pick-1]
            recipe,end=materialize(source,args.pin,path['steps'])
            require(digest(end)==path['source_sha256'],'source fingerprint mismatch')
            save_new(args.out,json.dumps(recipe,indent=2)+'\n')
        print(json.dumps(result,indent=2))
    except (Problem,ValueError,OSError,UnicodeError) as exc:
        parser.exit(2,f'search: {exc}\n')


if __name__=='__main__':
    main()
