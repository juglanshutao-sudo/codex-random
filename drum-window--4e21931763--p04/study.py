"""Recreate all quantitative evidence; --out selects a new or existing directory."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

from drum import analyze, anchored_layouts, cost, path_edges, read_case, replay, wait

ROOT = Path(__file__).resolve().parent
FILES = ('counterflow','fork','full')


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        csv.writer(stream).writerows(rows)


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    summary, edge_rows = {}, [('case','strategy','source','destination','wait')]
    dashboard = []
    for slug in FILES:
        case = read_case(ROOT / 'examples' / (slug + '.json'))
        result = analyze(case, 'train')
        summary[slug] = result
        dashboard.append({'id':slug,'case':case,'result':result})
        names = list(case['paths'])
        buffer = io.StringIO(newline='')
        writer = csv.writer(buffer)
        writer.writerow([*case['instructions'], *names])
        checked = 0
        for layout in anchored_layouts(case):
            per_path = []
            for trace in case['paths'].values():
                observed = replay(case, layout, trace, 0, capture=False)
                vector = [wait(case, layout, a, b) for a, b in zip(trace, trace[1:])]
                assert vector == observed['edge_waits']
                assert sum(vector) == observed['wait']
                assert observed['ticks'] == sum(vector) + sum(1+case['instructions'][i] for i in trace[:-1])
                assert observed['ticks'] % case['slots'] == 0
                per_path.append(observed['wait'])
                checked += 1
            writer.writerow([*layout.values(), *per_path])
        # Set mtime and filename explicitly so re-running yields identical gzip headers.
        with (out / (slug + '.csv.gz')).open('wb') as raw:
            with gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
                compressed.write(buffer.getvalue().encode())
        result['verified_traces'] = checked
        for strategy, layout in result['layouts'].items():
            unique = sorted({(a,b) for seq in case['paths'].values() for a,b in zip(seq,seq[1:])})
            edge_rows.extend((slug,strategy,a,b,wait(case,layout,a,b)) for a,b in unique)
    case = dashboard[0]['case']
    paths = [path_edges(case['paths'][name]) for name in ('reverse','forward')]
    sweep = [('reverse_per_10', 'source_wait','greedy_wait','trained_exact_wait','refit_floor')]
    all_costs = [(cost(case, lay, paths[0]), cost(case, lay, paths[1])) for lay in anchored_layouts(case)]
    for p in range(11):
        weights = lambda a, b: p * a + (10 - p) * b
        sample = [weights(*(cost(case, lay, ed) for ed in paths))
                  for lay in summary['counterflow']['layouts'].values()]
        sweep.append((p,*sample,min(weights(a,b) for a,b in all_costs)))
    write_csv(out / 'sweep.csv', sweep)
    write_csv(out / 'edges.csv', edge_rows)
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (out / 'demo-data.js').write_text('const studies = '+json.dumps(dashboard, ensure_ascii=False,
                                            separators=(',',':'))+';\n', encoding='utf-8')
    for name, result in summary.items():
        print(name, 'layouts', result['placements'], 'traces', result['verified_traces'],
              'train/holdout waits', [[v['wait'] for v in s.values()] for s in result['profiles'].values()],
              'ties', result['ties'], 'range', result['tie_ranges']['holdout'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    study(cli.parse_args().out)
