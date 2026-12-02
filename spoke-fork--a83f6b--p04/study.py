"""Run the registered geometry, measurement-error and support experiments."""
import argparse
import csv
import gzip
import io
import json
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np

from spoke import fem_frequencies, fit, frequencies, properties


LEVELS = (0.0, 0.001, 0.005, 0.020)
SEED = 48041
MODES = np.arange(1, 6)
METHODS = ('string', 'two', 'four')


@dataclass
class Case:
    name: str
    length: float
    diameter: float
    tension: float
    mu: float
    rigidity: float

    @property
    def beta(self):
        return np.pi**2 * self.rigidity / (self.tension * self.length**2)

    @property
    def hz(self):
        return frequencies(self.length, self.mu, self.tension, self.rigidity, MODES)


def cases():
    grid = product((0.185, 0.240, 0.295), (0.0016, 0.0018, 0.0020), (400., 800., 1200.))
    return [Case(f'C{i:02d}', length, diameter, tension, *properties(diameter))
            for i, (length, diameter, tension) in enumerate(grid, 1)]


def sample_fit(case, hz):
    string = 4 * case.mu * case.length**2 * hz[0]**2
    two = fit(case.length, case.mu, MODES[:2], hz[:2])
    four = fit(case.length, case.mu, MODES[:4], hz[:4])
    return {'string_t_N': string, 'two_t_N': two[0], 'two_d_Nm2': two[1],
            'four_t_N': four[0], 'four_d_Nm2': four[1], 'four_residual': four[2]}


def diagnostic(residual):
    return residual is None or bool(residual > 0.01)


def records(case, rng, amplitude):
    count = 256 if amplitude else 1
    base = case.hz[:4]
    for rep in range(count):
        hz = base * (1 + rng.uniform(-amplitude, amplitude, 4)) if amplitude else base
        measurements = {f'f{i}_Hz': f for i, f in enumerate(hz, 1)}
        yield {'case': case.name, 'amplitude': amplitude, 'rep': rep,
               **measurements, **sample_fit(case, hz)}


def write_table(path, rows):
    if not rows:
        raise ValueError('cannot write empty results table')
    if path.suffix == '.gz':
        with path.open('wb') as raw, gzip.GzipFile(fileobj=raw, filename='', mode='wb', mtime=0) as stream:
            with io.TextIOWrapper(stream, encoding='utf-8', newline='') as target:
                writer = csv.DictWriter(target, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    else:
        with path.open('w', encoding='utf-8', newline='') as target:
            writer = csv.DictWriter(target, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def summarize(group, lookup, alpha, category, name):
    rows = []
    for method in METHODS:
        for key, truth, unit in [('t', 'tension', 'N'), ('d', 'rigidity', 'Nm2')]:
            if method == 'string' and key == 'd':
                continue
            estimated = np.array([r[f'{method}_{key}_{unit}'] for r in group])
            reference = np.array([getattr(lookup[r['case']], truth) for r in group])
            signed = estimated / reference - 1
            absolute = np.abs(signed)
            rows.append(dict(group=category, name=name, amplitude=alpha, method=method,
                             parameter=truth, n=len(group), median_abs=float(np.median(absolute)),
                             p95_abs=float(np.quantile(absolute, .95)),
                             median_signed=float(np.median(signed)),
                             within_10pct=int(np.sum(absolute <= .10)),
                             nonphysical=int(np.sum(estimated <= 0 if key == 't' else estimated < 0))))
    return rows


def mesh_study(case):
    rows, fitted = [], []
    analytical = case.hz
    for support in ('pinned', 'left_clamped', 'both_clamped'):
        previous = None
        for mesh in (40, 80, 160):
            hz = fem_frequencies(case.length, case.mu, case.tension, case.rigidity, mesh, support)
            delta = np.max(np.abs(hz / previous - 1)) if previous is not None else None
            exact_error = np.max(np.abs(hz / analytical - 1)) if support == 'pinned' else None
            rows.append({'case': case.name, 'support': support, 'elements': mesh,
                         **{f'f{i}_Hz': f for i, f in enumerate(hz, 1)},
                         'max_mesh_change': delta, 'max_pinned_analytical_error': exact_error})
            if delta is not None and delta <= .001:
                break
            previous = hz
        else:
            raise ArithmeticError(f'{case.name} {support}: mesh did not converge')
        if exact_error is not None and exact_error >= .001:
            raise ArithmeticError(f'{case.name}: pinned frequency check failed')
        fitted.append({'case': case.name, 'support': support,
                       **{f'f{i}_Hz': f for i, f in enumerate(hz, 1)},
                       **sample_fit(case, hz)})
    return rows, fitted


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    geometry = cases()
    lookup = {c.name: c for c in geometry}
    # Explicit generator and case/amplitude/replicate/mode order for replay.
    rng = np.random.Generator(np.random.PCG64(SEED))
    raw, summaries, truth, missing, mesh, ends = [], [], [], [], [], []
    for case in geometry:
        truth.append({'case': case.name, 'L_m': case.length, 'd_m': case.diameter,
                      'mu_kg_m': case.mu, 'true_t_N': case.tension, 'true_d_Nm2': case.rigidity,
                      'beta': case.beta, **{f'f{i}_Hz': f for i, f in enumerate(case.hz, 1)}})
        for alpha in LEVELS:
            group = list(records(case, rng, alpha))
            if alpha == 0:
                row = group[0]
                for method in ('two', 'four'):
                    if max(abs(row[f'{method}_t_N']/case.tension - 1),
                           abs(row[f'{method}_d_Nm2']/case.rigidity - 1)) >= 1e-9:
                        raise ArithmeticError('analytical recovery failed')
                if abs((row['string_t_N']/case.tension - 1) / case.beta - 1) >= 1e-9:
                    raise ArithmeticError('string bias check failed')
            raw.extend(group)
            summaries.extend(summarize(group, lookup, alpha, 'case', case.name))
        wrong = case.hz[[0, 2, 3, 4]]
        missing.append({'case': case.name, **{f'label{i}_Hz': f for i, f in enumerate(wrong, 1)},
                        **sample_fit(case, wrong)})
        convergence, end_fits = mesh_study(case)
        mesh.extend(convergence)
        ends.extend(end_fits)
    ranked = sorted(geometry, key=lambda c: c.beta)
    strata = {f'tertile_{i+1}': {c.name for c in ranked[i*9:(i+1)*9]} for i in range(3)}
    flags = {}
    for alpha in LEVELS:
        sample = [r for r in raw if r['amplitude'] == alpha]
        summaries.extend(summarize(sample, lookup, alpha, 'pooled', 'all'))
        flags[str(alpha)] = [sum(diagnostic(r['four_residual']) for r in sample), len(sample)]
        for name, ids in strata.items():
            group = [r for r in sample if r['case'] in ids]
            summaries.extend(summarize(group, lookup, alpha, 'beta', name))
    primary = {(r['method'],r['parameter']):r for r in summaries
               if r['group']=='pooled' and r['amplitude']==.005}
    ratio = primary['four','tension']['median_abs'] / primary['string','tension']['median_abs']
    four, two = primary['four','rigidity'], primary['two','rigidity']
    result = {'seed':SEED, 'generator':'numpy.random.PCG64', 'noise_rows':len(raw)-len(geometry),
              'h1_ratio':ratio, 'h1_pass':ratio <= .5,
              'h2_four_hits':four['within_10pct'], 'h2_two_hits':two['within_10pct'],
              'h2_total':four['n'], 'h2_pass':four['within_10pct']/four['n'] >= .90 and
                   four['within_10pct'] > two['within_10pct'],
              'correct_label_diagnostic_positive_over_total': flags,
              'missing_second_diagnostic_positive_over_total':
                  [sum(diagnostic(r['four_residual']) for r in missing),len(missing)],
              'max_final_pinned_FEM_error':max(r['max_pinned_analytical_error'] for r in mesh
                                               if r['support']=='pinned' and r['elements']>=80),
              'strata':{name:sorted(ids) for name,ids in strata.items()}}
    for filename, table in [('spectra.csv.gz',raw),('truth.csv',truth),('metrics.csv',summaries),
                            ('missing.csv',missing),('mesh.csv',mesh),('supports.csv',ends)]:
        write_table(out / filename, table)
    (out/'decisions.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('results'))
    run(parser.parse_args().out)
