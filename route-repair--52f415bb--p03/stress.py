"""A cumulative road-closure stress experiment, separate from the registered suite."""
import argparse
import json
import random
from pathlib import Path
from routes import Grid, dijkstra
from study import digest, replay, write_csv
from traces import make_trace


def stress_trace(seed, count, mode):
    trace = make_trace('sparse', seed)
    graph = Grid(trace)
    rng = random.Random(seed + 183138)
    original = {(a,b):w for a,b,w in trace['edges']}
    choices = sorted(original)
    events = []
    for step in range(count):
        route = dijkstra(graph).path if mode == 'route' else []
        edges = [tuple(sorted(pair)) for pair in zip(route,route[1:])]
        # Active-route attacks accumulate. When disconnected, reopen a closed
        # link so the process can explore restoration as well as disconnection.
        if mode == 'route' and not edges:
            edges = [(a,b) for a,b in choices if b not in graph.adj[a]]
        a,b = rng.choice(edges or choices)
        weight = None if b in graph.adj[a] else original[a,b]
        change = [[a,b,weight]]
        graph.apply(change)
        events.append({'name':f'{mode}-{step+1}', 'set':change})
    trace['events'] = events
    return trace


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, summary = [], []
    for seed in range(4321,4329):
        for mode in ('uniform','route'):
            trace = stress_trace(seed,64,mode)
            stream = [dict(seed=seed,mode=mode,**r) for r,_ in replay(trace) if r['step']]
            rows.extend(stream)
            pops = {m:sum(r[m+'_valid'] for r in stream) for m in ('astar','lpa')}
            summary.append(dict(seed=seed,mode=mode,trace_sha256=digest(trace),
                                disconnected=sum(r['cost'] is None for r in stream),
                                path_hits=sum(r['touched_prior_path'] for r in stream),
                                ratio=pops['lpa']/pops['astar']))
    write_csv(out/'stress-steps.csv',rows)
    write_csv(out/'stress-summary.csv',summary)
    print(json.dumps({'events':len(rows),'traces':len(summary),'effective_edits':sum(r['edits'] for r in rows)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    run(parser.parse_args().out)
