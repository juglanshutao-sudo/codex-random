"""Post-protocol sensitivity analysis: who waits longer, at identical total workloads?"""
import argparse
from collections import Counter
from itertools import groupby
from pathlib import Path
from random import Random
from statistics import mean
from lab import interval, save, times
from model import Ticket, generate, simulate


def inputs(scene, seed):
    tickets = generate("fixed" if scene == "fixed" else "mixed", seed, 240)
    if scene in ("fixed", "mixed"):
        return tickets
    if scene == "spaced":
        services = [19, 1, 1, 1, 1, 1] * 40
    elif scene == "clustered":
        services = ([19] * 5 + [1] * 25) * 8
    else:
        services = [19] * 40 + [1] * 200
        Random(f"quota/{seed}").shuffle(services)
    return [Ticket(t.arrival, s) for t, s in zip(tickets, services)]


def measure(tickets, walk):
    static, _ = simulate(tickets, 'static', walk)
    guarded, _ = simulate(tickets, 'guarded', walk)
    base, waits = times(tickets, static), times(tickets, guarded)
    counts = Counter()
    for v, b, w in zip(guarded, base, waits):
        group = 'mover' if v.moves else 'stayer'
        counts[group] += 1
        counts[group+'_hurt'] += w > b
        counts[group+'_helped'] += w < b
        counts[group+'_extra'] += max(w-b, 0)
    counts['service_total'] = sum(t.service for t in tickets)
    counts['delta'] = mean(waits) - mean(base)
    return counts


def run(out):
    runs = []
    for scene in ("fixed","mixed","spaced","clustered","shuffled"):
        for walk in ((0,2,6) if scene in ("fixed","mixed") else (2,)):
            for seed in range(101,149):
                c = measure(inputs(scene, seed), walk)
                fields = [g+s for g in ('mover','stayer')
                          for s in ('','_hurt','_helped','_extra')]
                runs.append(dict(scene=scene, walk=walk, seed=seed,
                                 service_total=c['service_total'], delta=c['delta'],
                                 **{k:c[k] for k in fields}))
    groups = []
    for (scene,walk), records in groupby(runs, lambda r:(r['scene'], r['walk'])):
        rows = list(records)
        lo, hi = interval([r['delta'] for r in rows])
        for cohort in ('mover','stayer'):
            total = sum(r[cohort] for r in rows)
            hurt = sum(r[cohort+'_hurt'] for r in rows)
            helped = sum(r[cohort+'_helped'] for r in rows)
            groups.append(dict(scene=scene,walk=walk,cohort=cohort,n=total,hurt=hurt,
                               helped=helped, unchanged=total-hurt-helped,
                               hurt_rate=hurt/total if total else '',
                               extra_wait=sum(r[cohort+'_extra'] for r in rows),
                               service_min=min(r['service_total'] for r in rows),
                               service_max=max(r['service_total'] for r in rows),
                               all_delta=mean(r['delta'] for r in rows),ci_lo=lo,ci_hi=hi))
    save(out/'cohorts.csv', groups)
    save(out/'cohort-replicates.csv', runs)
    for r in groups:
        if r['walk'] == 2:
            print(f"{r['scene']:10} {r['cohort']:6} hurt={r['hurt']}/{r['n']} "
                  f"all Δ={r['all_delta']:+.3f}")


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    out=parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    run(out)
