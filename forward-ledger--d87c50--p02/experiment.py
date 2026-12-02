"""Predeclared deterministic benchmark, with per-input observations."""
import csv
from itertools import product
import json
import math
from pathlib import Path

from forward import Model, METHODS, ZERO, forward, exact_paths, fraction_log, decimal_log

DATA = Path(__file__).resolve().parent / 'data'
LENGTHS = (8, 64, 512, 2048)


def measure(ref, result, tol):
    if ref == ZERO or result == ZERO:
        return None, ref == result
    error = abs(ref - result)
    return error, error <= tol


def table(path, rows):
    with path.open('w', encoding='utf8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    short, grid, pairs = [], [], []
    first_fails = {}
    for name in ('ring', 'dense'):
        model = Model.load(DATA / (name + '.json'))
        sequences = [seq for length in range(5)
                     for seq in product(range(3), repeat=length)]
        sequences.extend([(3,), (0, 3), (2, 1, 3)])
        for seq in sequences:
            prob = exact_paths(model, seq)
            ref = fraction_log(prob)
            decimal_ref = decimal_log(model, seq)
            for method in METHODS:
                result = forward(model, seq, method)
                err, passed = measure(ref, result.logp, 1e-11)
                short.append(dict(model=name, symbols=''.join(map(str, seq)), method=method,
                                  exact=str(prob), ref_log=ref, decimal_log=decimal_ref,
                                  logp=result.logp, error=err, passed=passed))
        for stream, pattern in [('ordinary', [0, 1, 1, 0]), ('rare', [2])]:
            first = None
            for length in LENGTHS:
                seq = [pattern[t % len(pattern)] for t in range(length)]
                ref = decimal_log(model, seq)
                for method in METHODS:
                    observed = {}
                    for layout in ('full', 'nonzero'):
                        result = forward(model, seq, method, layout)
                        observed[layout] = result
                        err, passed = measure(ref, result.logp, 1e-8)
                        if method == 'raw' and not passed and first is None:
                            first = length
                        grid.append(dict(model=name, stream=stream, length=length, method=method,
                                         layout=layout, ref_log=ref, logp=result.logp, error=err,
                                         passed=passed, steps=result.steps, edges=result.edges))
                    if name == 'ring':
                        full, sparse = observed['full'], observed['nonzero']
                        _, equal = measure(full.logp, sparse.logp, 1e-8)
                        pairs.append(dict(stream=stream, length=length, method=method,
                                          full=full.edges, nonzero=sparse.edges,
                                          equal_steps=full.steps == sparse.steps, equal_log=equal))
            first_fails[f'{name}_{stream}'] = first
    trap = Model.load(DATA / 'step-trap.json')
    reference = fraction_log(exact_paths(trap, [1]))
    trap_res = {m: forward(trap, [1], m).as_json() for m in METHODS}
    stable = [row for row in grid if row['method'] in ('scaled', 'log')]
    early = all(first_fails[n+'_rare'] is not None and first_fails[n+'_ordinary'] is not None
                and first_fails[n+'_rare'] < first_fails[n+'_ordinary'] for n in ('dense', 'ring'))
    summary = dict(
        H1_all_pass=all(r['passed'] and measure(r['ref_log'],r['decimal_log'],1e-11)[1]
                         for r in short),
        H1_method_cases=len(short), H1_max_finite_error=max(r['error'] or 0 for r in short),
        H2_all_pass=all(r['passed'] for r in stable) and early,
        H2_raw_first_sampled_failure=first_fails,
        H2_max_finite_error={m:max(r['error'] for r in stable if r['method']==m
                                   and r['error'] is not None) for m in ('scaled','log')},
        H3_all_pass=all(r['full']==2*r['nonzero'] and r['equal_log'] and r['equal_steps']
                        for r in pairs), H3_pairs=len(pairs),
        C1_pass=(math.isfinite(reference) and trap_res['raw']['numeric_zero']
                 and trap_res['scaled']['numeric_zero']
                 and measure(reference,forward(trap,[1],'log').logp,1e-8)[1]),
        trap_reference=reference, trap_methods=trap_res,
    )
    table(out/'short.csv', short)
    table(out/'grid.csv', grid)
    table(out/'layouts.csv', pairs)
    (out/'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    return summary
