"""Execute the fixed experiment and retain observation-, trial- and cell-level evidence."""
import csv
import gzip
import io
import json
from contextlib import ExitStack
from pathlib import Path
from statistics import mean

from abel import Inversion, make_shell, noise_vector, peak_diagnosis, rmse
import numpy as np

PROTOCOL = Path(__file__).with_name('protocol.json')


def table(stack, path, columns):
    if path.suffix == '.gz':
        raw = stack.enter_context(path.open('wb'))
        compressed = stack.enter_context(gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0))
        stream = stack.enter_context(io.TextIOWrapper(compressed, encoding='utf-8', newline=''))
    else:
        stream = stack.enter_context(path.open('w', encoding='utf-8', newline=''))
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(columns)
    return writer


def write_study(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(PROTOCOL.read_text())
    hypothesis = {'H1': {}, 'H2': {}}
    with ExitStack() as stack:
        keys = ['cells','width','separation','noise']
        obs = table(stack, out/'observations.csv.gz', keys + ['seed','ray','clean','measured'])
        trial = table(stack, out/'trials.csv.gz', keys + ['seed','lambda','rmse','residual_rms','resolved','truth_resolved'])
        diagnostic_fields = ['reason', 'window_peak_count', 'left_window_peaks', 'right_window_peaks',
                             'pair', 'valley_index', 'valley_value', 'lower_peak', 'valley_drop_fraction']
        diagnostic = table(stack, out/'diagnostics.csv.gz', keys+['seed','lambda']+diagnostic_fields)
        grouped = table(stack, out/'conditions.csv', keys + ['lambda','mean_rmse','mean_residual_rms','resolved_fraction','rms_noise_gain'])
        for n in cfg['cells']:
            model = Inversion(n, cfg['outer_radius'], cfg['lambdas'])
            for width in cfg['width_sigma_cells']:
                for sep in [0] + cfg['double_separation_cells']:
                    shell = make_shell(n, width, sep, cfg['fine_cells_per_coarse'])
                    def detect(x):
                        return peak_diagnosis(x, shell.locations, cfg['peak_tolerance_cells'],
                                   cfg['min_peak_gap_cells'], cfg['min_valley_drop_fraction'])
                    truth_res = int(detect(shell.truth)['resolved']) if sep else ''
                    for noise in cfg['noise_peak_fractions']:
                        param = [n, width, sep, noise]
                        metrics = {lam: [] for lam in cfg['lambdas']}
                        for seed in cfg['seeds']:
                            y = shell.clean + noise*max(shell.clean)*noise_vector(n, seed)
                            obs.writerows(param + [seed, i, float(c), float(v)]
                                          for i,(c,v) in enumerate(zip(shell.clean, y)))
                            for lam, records in metrics.items():
                                x = model.solve(y, lam)
                                detected = ''
                                if sep:
                                    detail = detect(x)
                                    detected = int(detail['resolved'])
                                    diagnostic.writerow(param+[seed,lam]+[detail[k] for k in diagnostic_fields])
                                row = [rmse(x, shell.truth), rmse(model.a@x, y), detected]
                                records.append(row)
                                trial.writerow(param+[seed,lam]+row+[truth_res])
                        for lam, rows in metrics.items():
                            errs, resids, peaks = zip(*rows)
                            grouped.writerow(param+[lam, mean(errs), mean(resids), mean(peaks) if sep else '',
                                                   model.noise_gain(lam)])
                        if (width, sep, noise) == (1.35, 0, 0.05):
                            primary = metrics[cfg['primary_lambda']]
                            delta = [u[0]-v[0] for u,v in zip(primary, metrics[0.0])]
                            hypothesis['H1'][str(n)] = dict(mean_paired_rmse_change=mean(delta),
                                improved_trials=sum(d < 0 for d in delta), trials=len(delta), passed=mean(delta)<0)
                        if (width, sep, noise) == (0.65, 4, 0.01):
                            weak = mean(r[2] for r in metrics[0.0])
                            strong = mean(r[2] for r in metrics[cfg['strong_lambda']])
                            hypothesis['H2'][str(n)] = dict(baseline_resolved=weak,
                                strong_resolved=strong, trials=len(metrics[0.0]), passed=strong<weak)
    for result in hypothesis.values():
        result['supported'] = all(entry['passed'] for entry in result.values())
    (out/'hypotheses.json').write_text(json.dumps(hypothesis, indent=2)+'\n')
    return hypothesis
