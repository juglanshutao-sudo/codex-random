"""Prepare a crossdating remeasurement sheet from an annual width CSV."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import shutil
import statistics
import tempfile
from collections import Counter, defaultdict
from pathlib import Path


def read_widths(data):
    reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig'), newline=''), strict=True)
    if reader.fieldnames is None or set(reader.fieldnames) != {'core', 'year', 'width'} or len(reader.fieldnames) != 3:
        raise ValueError('CSV must have exactly the columns core,year,width')
    cores = defaultdict(dict)
    for row in reader:
        try:
            if None in row or None in row.values():
                raise ValueError('expected three fields')
            core = row['core'].strip()
            year = int(row['year'])
            width = float(row['width'])
            if not core or any(ord(c) < 32 for c in core):
                raise ValueError('core must be a nonempty single-line ID')
            if abs(year) > 10000:
                raise ValueError('year outside supported range −10000…10000')
            if width < 0 or not math.isfinite(width):
                raise ValueError('expected finite nonnegative width')
            if year in cores[core]:
                raise ValueError(f'duplicate {core} year {year}')
            cores[core][year] = width
        except ValueError as exc:
            raise ValueError(f'CSV line {reader.line_num}: {exc}') from exc
    if not cores:
        raise ValueError('no data rows')
    return cores


def diff_series(rows):
    return {y: math.log(v) - math.log(rows[y-1]) for y, v in rows.items()
            if v > 0 and rows.get(y-1, 0) > 0}


def correlation(x, y):
    # Near-constant log differences (e.g. exact geometric growth) have no
    # resolvable crossdating signal; guard against floating-point artifacts.
    if max(x)-min(x) <= 1e-12 or max(y)-min(y) <= 1e-12:
        return None
    return max(-1., min(1., statistics.correlation(x, y)))


def window_starts(lo, hi, window, step):
    # Include a right-anchored final window to cover the outermost wood.
    last = max(lo, hi-window+1)
    starts = list(range(lo, last+1, step))
    if starts[-1] != last:
        starts.append(last)
    return starts


def compare(core, start, end, signal, ref, shifts, args):
    years = [y for y in range(start, end+1)
             if y in signal and all(y+s in ref for s in shifts)]
    return score_window(core, start, end, signal, ref, shifts, args, years)


def score_window(core, start, end, signal, ref, shifts, args, years):
    scores = {}
    state = 'insufficient_overlap'
    best = []
    gain = None
    if len(years) >= args.min_pairs:
        x = [signal[y] for y in years]
        scores = {s: correlation(x, [ref[y+s] for y in years]) for s in shifts}
        if any(v is None for v in scores.values()):
            state = 'flat_signal'
        else:
            high = max(scores.values())
            best = [s for s in shifts if abs(scores[s]-high) <= 1e-10]
            gain = high - scores[0]
            if len(best) > 1:
                state = 'tied'
            elif high < args.min_r:
                state = 'weak_match'
            elif best[0] == 0:
                state = 'zero_best'
            elif gain < args.min_gain:
                state = 'small_gain'
            else:
                state = 'remeasure'
    return dict(core=core, start=start, end=end, status=state, pairs=len(years),
                years=years, zero_r=scores.get(0), best_shifts=best,
                gain=gain, scores=scores)


def assess_tree_influence(window, signal, tree_years, target_tree, shifts, args):
    """Drop each peer tree once and require the original support at every shift."""
    years = window['years']
    reference_years = sorted({year+s for year in years for s in shifts})
    peers = sorted({tree for y in reference_years for tree in tree_years[y]} - {target_tree})
    trials = []
    main_shift = window['best_shifts'][0]
    for omitted in peers:
        ref = {}
        for y in reference_years:
            remaining = [v for k,v in tree_years[y].items() if k not in (target_tree, omitted)]
            if len(remaining) >= args.min_peers:
                ref[y] = statistics.median(remaining)
        common = sum(all(y+s in ref for s in shifts) for y in years)
        trial = dict(core=window['core'], start=window['start'], end=window['end'],
                     shift=main_shift, omitted_tree=omitted, common_pairs=common,
                     required_pairs=len(years), outcome='coverage_loss', best_shifts='',
                     r_at_shift=None, zero_r=None, gain=None, trial_status='insufficient_overlap')
        if common == len(years):
            other = score_window(window['core'], window['start'], window['end'],
                                 signal, ref, shifts, args, years)
            retained = other['status']=='remeasure' and other['best_shifts']==[main_shift]
            trial.update(outcome='retained' if retained else 'changed',
                         best_shifts=json.dumps(other['best_shifts']), zero_r=other['zero_r'],
                         gain=other['gain'], r_at_shift=other['scores'][main_shift],
                         trial_status=other['status'])
        trials.append(trial)
    return trials


def intervals(windows):
    active = None
    for row in windows:
        flagged = row['status'] == 'remeasure'
        if active and (not flagged or row['core'] != active['core']
                       or row['best_shifts'][0] != active['shift'] or row['start'] > active['end']+1):
            yield active
            active = None
        if flagged:
            if active is None:
                active = dict(core=row['core'], start=row['start'], end=row['end'],
                              shift=row['best_shifts'][0], windows=0, retained=0, changed=0, coverage_loss=0)
            active['end'] = row['end']
            active['windows'] += 1
            for outcome, count in row['tree_omissions'].items():
                active[outcome] += count
    if active:
        yield active


def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def tree_map(path, widths):
    if path is None:
        return {k:k for k in widths}, None
    data = path.read_bytes()
    reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig'), newline=''), strict=True)
    if sorted(reader.fieldnames or []) != ['core', 'tree']:
        raise ValueError('tree map requires exactly the columns core,tree')
    mapping = {}
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f'tree map line {reader.line_num}: expected two fields')
        core, tree = (row[k].strip() for k in ('core','tree'))
        if not core or not tree or any(ord(c)<32 for c in core+tree):
            raise ValueError(f'tree map line {reader.line_num}: invalid ID')
        if core in mapping:
            raise ValueError(f'tree map line {reader.line_num}: repeated core {core}')
        mapping[core] = tree
    missing = sorted(widths.keys() - mapping.keys())
    unknown = sorted(mapping.keys() - widths.keys())
    if missing or unknown:
        raise ValueError(f'tree map mismatch: missing {missing}, unknown {unknown}')
    return mapping, hashlib.sha256(data).hexdigest()


def tree_series(widths, signals, mapping):
    # Identical complete width records in one tree represent a single profile.
    # Distinct profiles which happen to agree in one year remain independent radii.
    profiles = {}
    representatives = {}
    values = defaultdict(lambda: defaultdict(list))
    for core in sorted(widths):
        tree = mapping[core]
        key = (tree, tuple(sorted(widths[core].items())))
        rep = profiles.setdefault(key, core)
        representatives[core] = rep
        if core == rep:
            for year, delta in signals[core].items():
                values[year][tree].append(delta)
    years = {year:{tree:statistics.median(radii) for tree,radii in groups.items()}
             for year,groups in values.items()}
    return years, representatives


def connect_conflicts(jobs):
    conflicts = []
    for i, job in enumerate(jobs, 1):
        job.update(id=f'R{i}', conflict_ids=[])
    for i, a in enumerate(jobs):
        for b in jobs[i+1:]:
            if b['core'] != a['core'] or b['start'] > a['end']:
                break
            if b['shift'] == a['shift']:
                continue
            cid = f'C{len(conflicts)+1}'
            conflicts.append(dict(id=cid, core=a['core'], overlap_start=max(a['start'], b['start']),
                                  overlap_end=min(a['end'], b['end']), first=a['id'], first_shift=a['shift'],
                                  second=b['id'], second_shift=b['shift']))
            a['conflict_ids'].append(cid)
            b['conflict_ids'].append(cid)
    for job in jobs:
        job['conflict_ids'] = ' '.join(job['conflict_ids'])
    return conflicts


def scan(data, args, folder):
    widths = read_widths(data)
    signals = {core: diff_series(rows) for core, rows in widths.items()}
    mapping, map_hash = tree_map(args.tree_map, widths)
    tree_years, representatives = tree_series(widths, signals, mapping)
    peers_by_year = defaultdict(dict)
    for core, series in signals.items():
        for y, v in series.items():
            peers_by_year[y][core] = v
    shifts = range(-args.max_shift, args.max_shift+1)
    windows = []
    references = []
    influence = []
    for core in sorted(widths):
        ref = {}
        for y, tree_values in sorted(tree_years.items()):
            trees = sorted(t for t in tree_values if t != mapping[core])
            ids = sorted(k for k in peers_by_year[y] if mapping[k] != mapping[core])
            value = None
            if len(trees) >= args.min_peers:
                value = statistics.median(tree_values[t] for t in trees)
                ref[y] = value
            references.append(dict(core=core, target_tree=mapping[core], reference_year=y,
                                   median_diff=value, peer_count=len(trees),
                                   peer_trees=json.dumps(trees, ensure_ascii=False),
                                   peer_ids=json.dumps(ids, ensure_ascii=False)))
        lo, hi = min(widths[core]), max(widths[core])
        for start in window_starts(lo, hi, args.window, args.step):
            w = compare(core, start, min(hi, start+args.window-1), signals[core], ref, shifts, args)
            if w['status'] == 'remeasure':
                trials = assess_tree_influence(w, signals[core], tree_years, mapping[core], shifts, args)
                influence.extend(trials)
                w['tree_omissions'] = dict(sorted(Counter(t['outcome'] for t in trials).items()))
            windows.append(w)
    jobs = list(intervals(windows))
    conflicts = connect_conflicts(jobs)
    (folder/'windows.json').write_text(json.dumps(windows, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    write_csv(folder/'reference.csv', ['core','target_tree','reference_year','median_diff','peer_count','peer_trees','peer_ids'], references)
    write_csv(folder/'differences.csv', ['core','year','log_difference'],
              (dict(core=k,year=y,log_difference=v)
               for k in sorted(signals) for y,v in sorted(signals[k].items())))
    write_csv(folder/'tree_influence.csv',
              ['core','start','end','shift','omitted_tree','common_pairs','required_pairs','outcome',
               'best_shifts','r_at_shift','zero_r','gain','trial_status'], influence)
    write_csv(folder/'tree_map.csv', ['core','tree','profile_representative'],
              (dict(core=k, tree=mapping[k], profile_representative=representatives[k]) for k in sorted(mapping)))
    write_csv(folder/'remeasure.csv', ['id','core','start','end','shift','windows','conflict_ids','retained','changed','coverage_loss'], jobs)
    write_csv(folder/'conflicts.csv',
              ['id','core','overlap_start','overlap_end','first','first_shift','second','second_shift'], conflicts)
    counts = dict(sorted(Counter(w['status'] for w in windows).items()))
    run = dict(method='ring-shift/3', input_sha256=hashlib.sha256(data).hexdigest(),
               rows=sum(map(len,widths.values())), cores=len(widths), windows=len(windows),
               trees=len(set(mapping.values())), tree_map_sha256=map_hash,
               tree_assignment='explicit' if map_hash else 'each_core_assumed_independent',
               conflicts=len(conflicts), influence_trials=len(influence),
               parameters={k:v for k,v in vars(args).items() if k not in {'input','out','tree_map'}},
               statuses=counts, intervals=len(jobs))
    (folder/'run.json').write_text(json.dumps(run, indent=2)+'\n')
    return run, jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='UTF-8 CSV, core,year,width')
    parser.add_argument('--out', required=True, type=Path, help='new output directory')
    parser.add_argument('--tree-map', type=Path, help='optional complete core,tree CSV for grouping radii')
    parser.add_argument('--window', type=int, default=30, help='years per window (default 30)')
    parser.add_argument('--step', type=int, default=10, help='window start interval (default 10)')
    parser.add_argument('--max-shift', type=int, default=2, help='test both directions (default 2)')
    parser.add_argument('--min-peers', type=int, default=2, help='other independent trees required per reference year')
    parser.add_argument('--min-pairs', type=int, default=15, help='minimum common years (default 15)')
    parser.add_argument('--min-r', type=float, default=.35, help='minimum best r for remeasurement')
    parser.add_argument('--min-gain', type=float, default=.15, help='minimum improvement over zero shift')
    args = parser.parse_args()
    if not 3 <= args.min_pairs <= args.window or not 1 <= args.step <= args.window:
        parser.error('require 3 <= min-pairs <= window and 1 <= step <= window')
    if not 1 <= args.max_shift <= 100 or args.min_peers < 2:
        parser.error('require 1 <= max-shift <= 100 and at least two peers')
    if not -1 <= args.min_r <= 1 or not 0 <= args.min_gain <= 2:
        parser.error('require −1 <= min-r <= 1 and 0 <= min-gain <= 2')
    folder = None
    try:
        data = args.input.read_bytes()
        if args.out.exists():
            raise ValueError('output directory already exists; choose a new path')
        args.out.parent.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix='.ring-shift-', dir=args.out.parent))
        run, jobs = scan(data, args, folder)
        os.rename(folder, args.out)
    except (ValueError, csv.Error, OSError) as exc:
        parser.exit(2, f'ring-shift: {exc}\n')
    finally:
        if folder and folder.exists():
            shutil.rmtree(folder)
    print(f"{run['cores']} cores | {run['windows']} windows | {len(jobs)} remeasurement intervals")
    for job in jobs:
        print('{core}  labelled {start}…{end}  compare reference year = label {shift:+d}  ({windows} windows)'.format(**job))
        print('  Peer-tree omissions: {retained} retained, {changed} changed, {coverage_loss} lost coverage'.format(**job))
        if job['conflict_ids']:
            print('  Conflicting overlapping shifts:', job['conflict_ids'], '(see conflicts.csv)')
    print('Evidence:', args.out)


if __name__ == '__main__':
    main()
