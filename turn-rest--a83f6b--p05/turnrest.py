"""Turn Rest — evidence for page turns in a printed instrumental part."""
import argparse
import json
import sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from score import F, ScoreError, load, number, parse, seconds, unfold
from windows import SilenceIndex
from review import compare, fingerprint, note_limits


def timeline(measures, order, mapped, explain):
    sources = []
    notes = []
    edges = []
    now = F(0)
    for visit, index in enumerate(order):
        if visit:
            edges.append((visit,order[visit-1],index,now))
        length, busy = mapped[index]
        notes.extend((a+now,b+now) for a,b in busy)
        if explain:
            for (a,b),anchor in zip(busy,measures[index].anchors,strict=True):
                sources.append((a+now,b+now,dict(anchor,visit=visit+1)))
        now += length
    silence = SilenceIndex(notes,now)
    edges = [(visit,src,dst,now,*silence.around(now)) for visit,src,dst,now in edges]
    return edges, note_limits(sources,edges) if explain else {}


def display(value):
    return round(float(value),6)


def boundaries(measures, edges, minimum):
    return [dict(visit=visit+1, **{'from':measures[src].label,'to':measures[dst].label},
                 before_seconds=display(now-left), after_seconds=display(right-now),
                 seconds=display(right-left), meets_minimum=right-left >= minimum)
            for visit,src,dst,now,left,right in edges]


def audit(measures, edges, breaks, first_side, minimum):
    # Internal page 1 is the first music page. A cover shifts the first spread.
    shift = int(first_side=='right')
    pages = [1+bisect_right(breaks,i) for i in range(len(measures))]
    rows = []
    groups = defaultdict(list)
    for visit,src,dst,now,left,right in edges:
        p, q = pages[src],pages[dst]
        delta = (q-1+shift)//2 - (p-1+shift)//2
        if not delta:
            continue
        row = dict(visit=visit+1, **{'from':measures[src].label,'to':measures[dst].label},
                   from_page=p, to_page=q, direction='forward' if delta>0 else 'backward',
                   leaves=abs(delta), boundary_seconds=display(now), before_seconds=display(now-left),
                   after_seconds=display(right-now), seconds=display(right-left))
        rows.append(row)
        groups[left,right].append(row)
    for (left,right),group in groups.items():
        count = len(group)
        fits = right-left >= minimum*count
        manual = any(r['leaves']>1 for r in group)
        for row in group:
            row.update(shared_turns=count, result='manual' if manual else 'window' if fits else 'short')
    return rows


def suggestions(measures, edges, breaks, side, minimum, original):
    score = lambda turns: sum(r['result'] != 'window' for r in turns)
    before = score(original)
    if not before:
        return []
    systems = [i for i,m in enumerate(measures) if i and m.system]
    repairs = []
    for slot, old in enumerate(breaks):
        at = systems.index(old)
        for idx in (at-1,at+1):
            if not 0 <= idx < len(systems):
                continue
            new = systems[idx]
            if new in breaks:
                continue
            moved = sorted([n for n in breaks if n != old]+[new])
            after = score(audit(measures,edges,moved,side,minimum))
            if after < before:
                repairs.append(dict(page=slot+2,old_start=measures[old].label,
                                    new_start=measures[new].label,flags_before=before,flags_after=after))
    return sorted(repairs,key=lambda r:(r['flags_after'],r['page']))


def report(root, part=None, bpm=None, minimum=F(4), side='right', explain=False):
    measures,warnings,part_id = parse(root,part,bpm)
    order = unfold(measures)
    edges, limits = timeline(measures,order,seconds(measures,bpm),explain)
    breaks = [i for i,m in enumerate(measures) if i and m.page]
    base = dict(part=part_id,written_measures=len(measures),performed_measures=len(order),
                first_side=side,minimum_seconds=display(minimum),tempo='override' if bpm else 'score',
                bpm_override=display(bpm) if bpm else None,layout='explicit' if breaks else 'unknown',
                page_starts=[m.label for i,m in enumerate(measures) if not i or i in breaks] if breaks else [],
                warnings=warnings,turns=[],suggestions=[])
    if breaks:
        base['turns'] = audit(measures,edges,breaks,side,minimum)
        base['suggestions'] = suggestions(measures,edges,breaks,side,minimum,base['turns'])
    else:
        base['boundaries'] = boundaries(measures,edges,minimum)
        warnings.append('No explicit inter-measure page breaks. Confirm pagination in the printed part.')
    if explain:
        for row in base.get('boundaries',base['turns']):
            row['limits'] = limits[row['visit']]
    return base


def print_limits(row):
    if 'limits' in row:
        for side, anchors in row['limits'].items():
            names = [f"m.{a['measure']} visit {a['visit']} staff {a['staff']} voice {a['voice']} {a['pitch']}"
                     for a in anchors]
            print(f"    {side}: " + (', '.join(names) or 'performance edge'))


def text_report(rep):
    print(f"TURN REST  •  {rep['part']}  |  {rep['written_measures']} written measures, {rep['performed_measures']} played")
    rate = ('score tempo' if rep['bpm_override'] is None else f"fixed {rep['bpm_override']:g} quarter notes/min")
    print(f"First music page on {rep['first_side']}  |  {rate}  |  minimum {rep['minimum_seconds']:g} s")
    print('Page numbers start with the first music page.')
    if rep['layout']=='unknown':
        print('\nPAGINATION UNKNOWN — available musical boundaries')
        for r in rep['boundaries']:
            print(f"  visit {r['visit']:>3}  m.{r['from']} → {r['to']}   {r['seconds']:g} s")
            print_limits(r)
    else:
        print('\nPHYSICAL TURNS')
        if not rep['turns']:
            print('  No physical turns match the report criteria.')
        for r in rep['turns']:
            print(f"  {r['result'].upper():6}  visit {r['visit']:>3}  m.{r['from']} → {r['to']}  "
                  f"p.{r['from_page']} → {r['to_page']}  {r['direction']}  "
                  f"{r['seconds']:g} s ({r['before_seconds']:g} before + {r['after_seconds']:g} after)  "
                  f"{r['shared_turns']} turn(s) share the gap")
            print_limits(r)
        print('\nSINGLE BREAK MOVES')
        for r in rep['suggestions']:
            print(f"  Start p.{r['page']} at m.{r['new_start']} instead of m.{r['old_start']}. "
                  f"Flags across all visits: {r['flags_before']} → {r['flags_after']}.")
        if not rep['suggestions']:
            print('  No adjacent system move reduces the number of flagged visits.')
    if 'comparison' in rep:
        diff = rep['comparison']
        print(f"\nREVISION  flags {diff['flags_before']} → {diff['flags_after']}")
        for change in diff['changes']:
            def desc(info):
                if info is None:
                    return 'same spread'
                return f"p.{info['from_page']}→{info['to_page']} {info['direction']} {info['result']}"
            print(f"  visit {change['visit']}: {desc(change['before'])} → {desc(change['after'])}")
    for msg in rep['warnings']:
        print(f'  REVIEW  {msg}')
    print('\nWINDOW measures scored silence. Check cues, instrument changes and the printed layout.')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('score',type=Path,help='partwise MusicXML or compressed MXL file')
    p.add_argument('--part',help='part ID for a multipart score')
    p.add_argument('--bpm',help='override the entire tempo map, in quarter notes per minute')
    p.add_argument('--minimum',default='4',help='required seconds for one leaf (default 4)')
    p.add_argument('--first-side',choices=('left','right'),default='right')
    p.add_argument('--explain',action='store_true',help='identify the notes limiting each side of a window')
    p.add_argument('--compare',type=Path,metavar='REVISED',help='compare a pagination-only revision by played visit')
    p.add_argument('--windows-only',action='store_true',help='show only turns or musical boundaries meeting the minimum')
    p.add_argument('--format',choices=('text','json'),default='text')
    args = p.parse_args(argv)
    try:
        minimum = number(args.minimum,'--minimum')
        bpm = number(args.bpm,'--bpm') if args.bpm is not None else None
        root = load(args.score)
        found = report(root,args.part,bpm,minimum,args.first_side,args.explain)
        if args.compare:
            revision = load(args.compare)
            if fingerprint(root,found['part']) != fingerprint(revision,found['part']):
                raise ScoreError('different musical content: comparison accepts pagination-only revisions')
            revised = report(revision,found['part'],bpm,minimum,args.first_side)
            found['comparison'] = compare(found,revised)
    except (ValueError, OSError, KeyError, ParseError, BadZipFile, RuntimeError, NotImplementedError) as exc:
        p.exit(2,f'turnrest: {exc}\n')
    if args.windows_only:
        found['turns'] = [r for r in found['turns'] if r['result'] == 'window']
        if 'boundaries' in found:
            found['boundaries'] = [r for r in found['boundaries'] if r['meets_minimum']]
    if args.format=='json':
        print(json.dumps(found,ensure_ascii=False,indent=2))
    else:
        text_report(found)


if __name__=='__main__':
    main()
