#!/usr/bin/env python3
"""Batch QAP field cards for ordinary plutonic rocks. Python 3.9+."""
import argparse
import csv
import json
import os
import re
import sys
import shutil
import stat
from hashlib import sha256
from collections import Counter
from fractions import Fraction as R
from pathlib import Path

import rounding

MINERALS = ('Q', 'A', 'P', 'M', 'F')
CUTS = (0, 10, 35, 65, 90, 100)  # A as a percentage of A+P, increasing.
ROOTS = {
    '1a': ('quartzolite',), '1b': ('quartz-rich granitoid',),
    '2': ('alkali feldspar granite',), '3a': ('syenogranite',),
    '3b': ('monzogranite',), '4': ('granodiorite',), '5': ('tonalite',),
    '6': ('alkali feldspar syenite',), '7': ('syenite',),
    '8': ('monzonite',), '9': ('monzodiorite', 'monzogabbro'),
    '10': ('diorite', 'gabbro', 'anorthosite'),
}
for field in ('6','7','8','9','10'):
    ROOTS[field + '*'] = tuple('quartz ' + name for name in ROOTS[field])
BANDS = ((0, 5, ('10','9','8','7','6')),
         (5, 20, ('10*','9*','8*','7*','6*')),
         (20, 60, ('5','4','3b','3a','2')),
         (60, 90, ('1b',)), (90, 100, ('1a',)))

def fields_for(q, r):
    result = []
    for lo, hi, fields in BANDS:
        if lo <= q <= hi:
            if len(fields) == 1:
                result.extend(fields)
            else:
                for low, high, field in zip(CUTS, CUTS[1:], fields):
                    if low <= r <= high:
                        result.append(field)
    return result

def number(raw, label, integral=False):
    pattern = r'[0-9]+' if integral else r'(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)'
    if len(raw) > 100 or not re.fullmatch(pattern, raw):
        raise ValueError(f'{label}: expected nonnegative ' + ('integer' if integral else 'decimal'))
    return R(raw)

def classify(row, mode):
    raw = {k: row[k].strip() for k in row}
    if not raw['sample_id']:
        raise ValueError('empty sample_id')
    counts = mode == 'counts'
    quantities = {}
    has_trace = []
    step = limit = R(0)
    if not counts:
        step = number(raw['resolution'], 'resolution')
        if not 0 < step <= 1:
            raise ValueError('resolution must be in (0,1] percent')
        if raw.get('trace_limit'):
            limit = number(raw['trace_limit'], 'trace_limit')
            if not 0 < limit <= 100:
                raise ValueError('trace_limit must be in (0,100] percent')
    for k in MINERALS:
        if not counts and raw[k].lower() == 'tr':
            if not limit:
                raise ValueError(f'{k}: tr needs a trace_limit in percent')
            has_trace.append(k)
        else:
            v = number(raw[k], k, integral=counts)
            if not counts and (v > 100 or v % step):
                raise ValueError(f'{k}: exceeds 100 or does not match resolution')
            quantities[k] = v
    total = sum(quantities.values())
    if counts and total == 0:
        raise ValueError('total point count is zero')
    if raw.get('points_counted'):
        n = number(raw['points_counted'], 'points_counted', integral=True)
        if not n or (counts and n != total):
            raise ValueError('points_counted must be positive and match count-mode total')
    result = {'status':'', 'reason':'', 'fields':[], 'names':[], 'next_observation':[]}
    if not counts:
        bounds = rounding.intervals(quantities, has_trace, step, limit)
        result['rounding'] = rounding.analyze(bounds, BANDS, CUTS)
        if result['rounding']['crosses_boundary']:
            result['next_observation'].append('Reported precision permits multiple QAP fields; inspect the feasible fields.')
        if result['rounding']['crosses_scope_boundary']:
            result['next_observation'].append('Rounded modes straddle the M = 90% scope limit; verify the whole-rock mode.')
    def stop(status, reason, advice):
        result.update(status=status, reason=reason)
        result['next_observation'].append(advice)
        return result
    if has_trace:
        return stop('needs_review', 'trace_in_group:' + ','.join(has_trace),
                    'See rounding.possible_fields and quantify the censored group for a point estimate.')
    q, a, p, m, f = [quantities[k] for k in MINERALS]
    m_pct = m * 100/total if counts else m
    result['M_percent'] = str(m_pct)
    if q and f:
        return stop('out_of_scope','Q_and_F','Recheck quartz and feldspathoid identifications.')
    if m_pct >= 90:
        return stop('out_of_scope','M_ge_90','Use the ultramafic mineral assemblage and its classification diagrams.')
    if f:
        return stop('out_of_scope','F_present','Use the lower FAP triangle.')
    if not q+a+p:
        return stop('out_of_scope','no_QAP','Collect a measurable felsic mode.')
    qap = [100*v/(q+a+p) for v in (q,a,p)]
    r = 100*a/(a+p) if a+p else None
    fields = fields_for(qap[0],r)
    if not counts and set(fields) - set(result['rounding']['possible_fields']):
        result['next_observation'].append('Some nominal fields are incompatible with 100% closure at the reported precision.')
    names = [name for field in fields for name in ROOTS[field]]
    status = 'boundary' if len(fields)>1 else 'composite' if len(names)>1 else 'field'
    result.update(status=status, fields=fields, names=names,
                  QAP_percent_exact=dict(zip('QAP',map(str,qap))),
                  A_of_feldspars_percent_exact=str(r) if r is not None else None,
                  barycentric_xy=[round(float((qap[2]+qap[0]/2)/100),9),
                                  round(float(qap[0]/100)*3**0.5/2,9)])
    if len(fields)>1:
        result['next_observation'].append('Recount Q/A/P on a representative area to resolve the dividing line.')
    if any(field.rstrip('*') in {'9','10'} for field in fields):
        result['next_observation'].append('Determine average plagioclase anorthite content (An mol%).')
    if any(field.rstrip('*')=='10' for field in fields):
        result['next_observation'].append('Check colour index and plagioclase abundance for anorthosite; examine mafic mineral proportions for gabbroic subtypes.')
    return result

def read_cards(path, mode):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        reader = csv.reader(stream,strict=True)
        columns = next(reader,[])
        needed = set(('sample_id',*MINERALS))
        if mode == 'modal':
            needed.add('resolution')
        if needed - set(columns) or len(columns)!=len(set(columns)) or '' in columns:
            raise ValueError('expected unique headers including ' + ','.join(sorted(needed)))
        cards = []
        seen = set()
        for record in reader:
            if not record:
                continue
            raw = dict(zip(columns,record))
            card = {'line':reader.line_num, 'sample_id':raw.get('sample_id','').strip(), 'raw':raw}
            try:
                if len(record)!=len(columns):
                    card['raw_columns'] = record
                    raise ValueError('wrong number of columns')
                if card['sample_id'] in seen:
                    raise ValueError('duplicate sample_id')
                card.update(classify(raw,mode))
                seen.add(card['sample_id'])
            except ValueError as exc:
                card.update(status='invalid',reason=str(exc),fields=[],names=[],next_observation=[])
            cards.append(card)
        if not cards:
            raise ValueError('no sample records')
        return cards

def publish(outputs):
    """Stage every destination and its original before replacing any destination."""
    staging = {}
    replaced = []
    recovery = set()
    try:
        for path, content in outputs:
            # Acquiring per-target directories excludes competing fieldcard writers.
            # A prior interrupted process leaves its recovery material discoverable.
            key = sha256(os.fsencode(path.name)).hexdigest()[:24]
            folder = path.parent / ('.fieldcard-' + key)
            try:
                folder.mkdir(mode=0o700)
            except FileExistsError:
                raise ValueError(f'{path}: output busy; inspect {folder} before retrying') from None
            staging[path] = folder
            try:
                mode = path.lstat().st_mode
            except FileNotFoundError:
                mode = None
            if mode is not None:
                if not stat.S_ISREG(mode) or not os.access(path, os.W_OK):
                    raise ValueError(f'{path}: expected a writable regular output file')
                shutil.copy2(path, folder / 'old')
            (folder / 'new').write_text(content, encoding='utf8')
        for path, folder in staging.items():
            os.replace(folder / 'new', path)
            replaced.append(path)
    except BaseException as publication_error:
        for path in reversed(replaced):
            folder = staging[path]
            try:
                if (folder / 'old').exists():
                    os.replace(folder / 'old', path)
                else:
                    path.unlink()
            except OSError:
                recovery.add(folder)
        if recovery:
            locations = ', '.join(map(str, sorted(recovery)))
            raise OSError(f'{publication_error}; rollback needs attention at {locations}') from publication_error
        raise
    finally:
        for folder in staging.values():
            if folder not in recovery:
                shutil.rmtree(folder)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['counts','modal'])
    parser.add_argument('input',type=Path,help='UTF-8 CSV, one sample per line')
    parser.add_argument('--json',type=Path,help='archive path (default stdout)')
    parser.add_argument('--svg',type=Path,help='optional standalone vector field sheet')
    args = parser.parse_args()
    try:
        paths = [path.resolve() for path in (args.input,args.json,args.svg) if path]
        existing = [path for path in paths if path.exists()]
        if len(set(paths))!=len(paths) or any(a.samefile(b) for i,a in enumerate(existing) for b in existing[i+1:]):
            raise ValueError('input and output paths must be distinct')
        cards = read_cards(args.input,args.mode)
        summary = dict(Counter(c['status'] for c in cards))
        report = json.dumps({'schema':'fieldcard/2','mode':args.mode,'summary':summary,
                             'samples':cards},ensure_ascii=False,indent=2)+'\n'
        outputs = []
        if args.svg:
            from triangle import render
            outputs.append((args.svg, render(cards)))
        if args.json:
            outputs.append((args.json, report))
        publish(outputs)
        if not args.json:
            sys.stdout.write(report)
        print(' | '.join(f'{key} {n}' for key,n in summary.items()),file=sys.stderr)
        return 1 if summary.get('invalid') else 0
    except (OSError,ValueError,csv.Error) as exc:
        print('fieldcard:',exc,file=sys.stderr)
        return 2

if __name__ == '__main__':
    sys.exit(main())
