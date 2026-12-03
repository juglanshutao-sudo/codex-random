"""Post-hoc comparison of moving a loop cut with moving a tuning anchor."""
import csv
from pathlib import Path
from experiment import corpus, dump
from tuning import solve


def pair(chords, anchor):
    return [solve(chords, 8, mode, anchor)['metrics']['worst_cents'] for mode in ('fixed', 'adaptive')]


def scan_origins(output):
    output = Path(output)
    output.mkdir(exist_ok=True, parents=True)
    records, loops = [], []
    max_gap = 0.
    for name, score in corpus():
        ring = score[:-1]
        seen, by_cut = set(), []
        original = pair(score, 0)
        for k in range(len(ring)):
            rotated = ring[k:]+ring[:k]
            key = tuple(rotated)
            if key in seen:
                continue
            seen.add(key)
            closed = rotated+rotated[:1]
            old_anchor = (-k) % len(ring)
            fixed, adaptive = pair(closed, 0)
            pinned = pair(closed, old_anchor)
            max_gap = max(max_gap, *(abs(x-y) for x, y in zip(original, pinned)))
            gain = 0. if fixed < 1e-7 else 1-adaptive/fixed
            entry = dict(loop=name, cut_index=k, new_start=rotated[0].name,
                         retained_anchor_event=old_anchor+1, fixed=fixed, adaptive=adaptive,
                         relative_drop=gain, retained_fixed=pinned[0], retained_adaptive=pinned[1])
            by_cut.append(entry)
        records.extend(by_cut)
        worst = min(by_cut, key=lambda row: row['relative_drop'])
        best = max(by_cut, key=lambda row: row['relative_drop'])
        loops.append(dict(loop=name, distinct_cuts=len(by_cut), original=by_cut[0]['relative_drop'],
                          min_drop=worst['relative_drop'], min_cut=worst['cut_index'],
                          max_drop=best['relative_drop'], max_cut=best['cut_index']))
    with (output/'cuts.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    report = dict(primary=False, budget_cents=8, cuts=len(records), loops=loops,
                  max_same_anchor_error_cents=max_gap)
    dump(output/'summary.json', report)
    return report
