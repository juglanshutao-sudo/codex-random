#!/usr/bin/env python3
"""Build an inspectable review queue for two native Praat interval tiers."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import sys
import tempfile

from alignment import align
from phone_map import PhoneMap
from grid_io import Grid, GridError, Tier, decimal_text as dt, number, read_grid, write_grid


def partners(options):
    return ','.join(str(j+1) for j in sorted(i for i in options if i is not None)) + (
        (',gap' if len(options)>1 else 'gap') if None in options else '')


def boundary_status(i, phones, others, options):
    left,right = options[i],options[i+1]
    if len(left) != 1 or len(right) != 1:
        return None,'ambiguous_partner'
    j,k = next(iter(left)),next(iter(right))
    if j is None or k is None:
        return None,'missing_partner'
    if k != j+1:
        return None,'intervening_phone'
    if phones[i].label != others[j].label or phones[i+1].label != others[k].label:
        return None,'label_substitution'
    return j,'measured'


def tsv(path, fields, rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(rows)


def make_report(rt, ct, threshold, out, domain=None, mapping=None):
    start,end = (rt.start,rt.end) if domain is None else domain
    r,c = rt.items,ct.items
    r_keys = mapping.apply(r,'reference') if mapping else r
    c_keys = mapping.apply(c,'candidate') if mapping else c
    a = align(r_keys,c_keys)
    rows, boundary_rows, queue = [],[],[]
    counts = Counter()
    for i,j in a.pairs:
        p = r[i] if i is not None else None
        q = c[j] if j is not None else None
        op = ('insert' if p is None else 'delete' if q is None else
              'match' if r_keys[i].label == c_keys[j].label else 'substitute')
        relation = ('unpaired' if p is None or q is None else 'different' if op=='substitute'
                    else 'literal' if p.label==q.label else 'equivalent')
        ambiguous = (i is not None and len(a.ref_options[i])>1) or (j is not None and len(a.cand_options[j])>1)
        counts[op] += 1
        ri = '' if i is None else i+1
        cj = '' if j is None else j+1
        def fields(x):
            return [x.label,dt(x.start),dt(x.end)] if x else ['','','']
        rows.append([op,int(ambiguous),ri,*fields(p),cj,*fields(q),
                     '' if i is None else partners(a.ref_options[i]),
                     '' if j is None else partners(a.cand_options[j]),
                     '' if p is None else r_keys[i].label, '' if q is None else c_keys[j].label, relation])
        if ambiguous or op != 'match':
            focus = p if p else q
            label = 'ambiguous' if ambiguous else op
            queue.append((1,0,(focus.start+focus.end)/2,label,f'R{ri or "–"}/C{cj or "–"}',
                          f'{p.label!r} → {q.label!r}' if p and q else repr(focus.label)))
    used_c = set()
    measured = flagged = 0
    for i in range(len(r)-1):
        j,status = boundary_status(i,r_keys,c_keys,a.ref_options)
        ref_time = r[i].end
        if j is None:
            boundary_rows.append([i+1,dt(ref_time),'','','',status])
            continue
        used_c.add(j)
        measured += 1
        shift = 1000*(c[j].end-ref_time)
        if abs(shift)>threshold:
            flagged += 1
            status = 'over_threshold'
            queue.append((0,-abs(shift),ref_time,'boundary',f'R{i+1}/C{j+1}',
                          f'{r[i].label!r} | {r[i+1].label!r}  {dt(shift)} ms'))
        boundary_rows.append([i+1,dt(ref_time),j+1,dt(c[j].end),dt(shift),status])
    for j in range(len(c)-1):
        if j not in used_c:
            _,status = boundary_status(j,c_keys,r_keys,a.cand_options)
            boundary_rows.append(['','',j+1,dt(c[j].end),'',status])

    queue.sort()
    marks = defaultdict(list)
    qrows = []
    for rank,(_,__,time,kind,indices,detail) in enumerate(queue,1):
        marks[time].append(f'#{rank} {kind} {indices} {detail}')
        qrows.append([rank,kind,dt(time),indices,detail])
    tsv(out/'pairs.tsv',['operation','ambiguous','ref_id','ref_label','ref_start_s','ref_end_s',
                         'cand_id','cand_label','cand_start_s','cand_end_s','ref_possible_cand','cand_possible_ref',
                         'ref_comparison_label','cand_comparison_label','relation'],rows)
    tsv(out/'boundaries.tsv',['ref_left_id','ref_s','cand_left_id','cand_s','cand_minus_ref_ms','status'],boundary_rows)
    tsv(out/'queue.tsv',['rank','kind','listen_at_s','indices','detail'],qrows)
    result = Grid(start, end, (
        replace(rt,name='reference'),replace(ct,name='candidate'),
        Tier('TextTier','review',start,end,tuple((t,' / '.join(marks[t])) for t in sorted(marks)))))
    write_grid(result,out/'review.TextGrid')
    summary = dict(global_domain_s=[dt(start),dt(end)], selected_domain_s=[dt(rt.start),dt(rt.end)],
                   ref_tier=rt.name,cand_tier=ct.name,threshold_ms=dt(threshold),
                   edit_distance=a.edits,paired_endpoint_cost_s=dt(a.time_cost),multiple_optimal_paths=a.multiple,
                   representative_operations=dict(counts),ref_internal=len(r)-1,cand_internal=len(c)-1,
                   measured=measured,over_threshold=flagged,queue_items=len(queue))
    summary['label_mapping'] = mapping.archive(r,c,out) if mapping else dict(mode='literal')
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    return summary


def run(args):
    threshold = number(args.threshold_ms)
    if threshold < 0:
        raise GridError('阈值必须非负')
    grids = [read_grid(p) for p in (args.reference,args.candidate)]
    rt,ct = [g.select(name) for g,name in zip(grids,(args.ref_tier,args.cand_tier))]
    for path,grid,tier in zip((args.reference,args.candidate),grids,(rt,ct)):
        if tier.start < grid.start or tier.end > grid.end:
            raise GridError(f'{Path(path).name} 的层 {tier.name!r} [{dt(tier.start)}, {dt(tier.end)}] '
                            f'超出文件时间域 [{dt(grid.start)}, {dt(grid.end)}]；请核对层或修正时间域')
    domain = grids[0].start,grids[0].end
    if domain != (grids[1].start,grids[1].end) or (rt.start,rt.end)!=(ct.start,ct.end):
        raise GridError('两个文件与所选层的时间域须分别完全一致，请核对话段和单位')
    mapping = PhoneMap.read(args.label_map) if args.label_map is not None else None
    out = Path(args.out)
    if out.exists() or out.is_symlink():
        raise GridError(f'输出路径已存在 {out}；请指定新目录')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.verdict-') as temp:
        # Staging stays on the same filesystem so results become visible together.
        stage = Path(temp)/'report'
        stage.mkdir()
        summary = make_report(rt,ct,threshold,stage,domain,mapping)
        stage.rename(out)
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference',help='人工或参考 TextGrid')
    p.add_argument('candidate',help='待审 TextGrid')
    p.add_argument('--ref-tier',default='phones')
    p.add_argument('--cand-tier',default='phones')
    p.add_argument('--threshold-ms',default='20',help='绝对差严格大于此值进入复核')
    p.add_argument('--label-map',metavar='FILE.json',help='可选：参考侧与待审侧的显式音素等价映射')
    p.add_argument('--out',required=True,help='新建结果目录')
    args = p.parse_args()
    try:
        s = run(args)
    except (ValueError,OSError) as exc:
        p.exit(2,f'Phone Verdict — {exc}\n')
    print(f"已写入 {args.out}。可测边界 {s['measured']}，越阈 {s['over_threshold']}，复核项 {s['queue_items']}。")


if __name__=='__main__':
    main()
