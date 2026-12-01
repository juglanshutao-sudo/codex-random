"""Paired common-mode calibration stress on the original clean and primary spectra."""
import argparse
import csv
import gzip
from itertools import product
from pathlib import Path

import numpy as np

from study import write_table


MODES = np.arange(1., 5.)
DESIGN = np.column_stack((np.ones(4), MODES**2))


def refit(length, mu, hz):
    """Independently fit multiple spectra by solving an ordinary design matrix."""
    y = 4 * mu * length**2 * (hz / MODES)**2
    intercept, slope = np.linalg.lstsq(DESIGN, y.T, rcond=None)[0]
    fitted = intercept[:, None] + slope[:, None] * MODES**2
    if np.any(fitted < 0):
        raise ValueError('simulated spectrum yielded an imaginary fitted frequency')
    residual = np.max(np.abs(np.sqrt(fitted / y) - 1.), axis=1)
    return np.column_stack((intercept, slope * (length / np.pi)**2, residual))


def run(source, out):
    truth = {}
    with (source/'truth.csv').open() as stream:
        for row in csv.DictReader(stream):
            truth[row['case']] = tuple(float(row[key]) for key in ('L_m','mu_kg_m','true_t_N','true_d_Nm2'))
    inputs = {case:{0.:[], .005:[]} for case in truth}
    with gzip.open(source/'spectra.csv.gz','rt') as stream:
        for row in csv.DictReader(stream):
            level = float(row['amplitude'])
            if level in (0.,.005):
                inputs[row['case']][level].append([float(row[f'f{i}_Hz']) for i in range(1,5)] +
                    [float(row[key]) for key in ('four_t_N','four_d_Nm2','four_residual')])
    detailed, summaries = [], []
    for span, mass, clock in product((.95,1.,1.05),(.97,1.,1.03),(.98,1.,1.02)):
        settings = {'span_factor':span, 'linear_density_factor':mass, 'frequency_factor':clock}
        t_factor = mass * span**2 * clock**2
        d_factor = mass * span**4 * clock**2
        factor = np.array([t_factor, d_factor])
        for level in (0.,.005):
            residuals, errors, corrected_errors, law_errors = [], [], [], []
            for case, (length, mu, tension, rigidity) in truth.items():
                entries = np.asarray(inputs[case][level])
                if len(entries) != (256 if level else 1):
                    raise ValueError(f'{case} incomplete source spectra for amplitude {level}')
                measured_hz = entries[:,:4] * clock
                result = refit(length*span, mu*mass, measured_hz)
                estimate, residual = result[:,:2], result[:,2]
                baseline, original_residual = entries[:,4:6], entries[:,6]
                recovered = estimate / factor
                max_law_error = np.max(np.abs(recovered/baseline-1.))
                max_residual_change = np.max(np.abs(residual-original_residual))
                if max(max_law_error,max_residual_change) >= 1e-9:
                    raise ArithmeticError(f'{case}: calibration invariance failed')
                relative = estimate / [tension,rigidity] - 1.
                corrected_errors.extend(recovered / [tension,rigidity] - 1.)
                errors.extend(relative)
                law_errors.append([max_law_error,max_residual_change])
                residuals.extend(residual)
                if level == 0:
                    detailed.append({'case':case, **settings, 'L_input_m':length*span,
                        'mu_input_kg_m':mu*mass,
                        **{f'f{i}_input_Hz':v for i,v in enumerate(measured_hz[0],1)},
                        'T_N':estimate[0,0], 'EI_Nm2':estimate[0,1], 'relative_residual':residual[0],
                        'T_relative_error':relative[0,0], 'EI_relative_error':relative[0,1],
                        'calibrated_T_N':recovered[0,0], 'calibrated_EI_Nm2':recovered[0,1]})
            residuals = np.array(residuals)
            errors = np.abs(np.array(errors))
            med_corrected = np.median(np.abs(corrected_errors),axis=0)
            summaries.append({**settings,'base_noise':level,'spectra':len(errors),
                'theoretical_T_factor':t_factor,'theoretical_EI_factor':d_factor,
                'T_median_abs_error':np.median(errors[:,0]),'EI_median_abs_error':np.median(errors[:,1]),
                'calibrated_T_median_abs_error':med_corrected[0],
                'calibrated_EI_median_abs_error':med_corrected[1],
                'residual_alert_count':int(np.sum(residuals>.01)),
                'T_error_over_10pct_without_alert':int(np.sum((errors[:,0]>.1)&(residuals<=.01))),
                'EI_error_over_10pct_without_alert':int(np.sum((errors[:,1]>.1)&(residuals<=.01))),
                'max_scaling_law_relative_error':max(r[0] for r in law_errors),
                'max_absolute_residual_change':max(r[1] for r in law_errors)})
    out.mkdir(parents=True,exist_ok=True)
    write_table(out/'calibration-clean.csv',detailed)
    write_table(out/'calibration-summary.csv',summaries)
    print(f'{len(detailed)} noiseless fits, {len(summaries)} summaries; '
          f"{sum(r['spectra'] for r in summaries)} total fitted spectra")


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path(__file__).resolve().parent/'results')
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'results')
    args=parser.parse_args()
    run(args.source,args.out)
