#!/usr/bin/env python3
"""Blind, iterative transit search on Kepler long-cadence DR25 FITS light curves.

Run: python analyze.py --data data --output results.json
Requires numpy, scipy, astropy. Times are BKJD (BJD_TDB − 2454833).
"""
import argparse
import json
from pathlib import Path

import astropy
import numpy as np
from astropy.io import fits
from astropy.timeseries import BoxLeastSquares
from scipy.ndimage import median_filter


SEARCH_DURATIONS = np.array([0.06, 0.09, 0.13, 0.18, 0.24, 0.30])
CADENCE_DAYS = 29.4244 / 1440


def mad_sigma(values):
    return 1.4826 * np.median(np.abs(values - np.median(values)))


def load_curves(folder):
    times, fluxes, quarters = [], [], []
    metadata, total = [], 0
    products = sorted([*folder.rglob('*llc.fits'), *folder.rglob('*llc.fits.gz')])
    if not products:
        raise ValueError(f'No Kepler long-cadence FITS files in {folder}')
    for file in products:
        with fits.open(file) as hdus:
            data = hdus[1].data
            assert hdus[0].header['KEPLERID'] == 8644288
            assert hdus[1].header['TIMESYS'] == 'TDB' and hdus[1].header['BJDREFI'] == 2454833
            quarter = hdus[0].header['QUARTER']
            t = np.array(data['TIME'], dtype=float)
            flux = np.array(data['PDCSAP_FLUX'], dtype=float)
            good = np.isfinite(t) & np.isfinite(flux) & (flux > 0) & (data['SAP_QUALITY'] == 0)
        total += len(t)
        t, flux = t[good], flux[good]
        t_blocks, f_blocks = [], []
        # Long interruptions and quarter boundaries can introduce offsets. A
        # symmetric running median follows slow trends without bridging gaps.
        segments = np.split(np.arange(len(t)), np.where(np.diff(t) > 0.5)[0] + 1)
        for ix in segments:
            if len(ix) < 35:
                continue
            window = min(97, 2 * ((len(ix) - 1) // 2) + 1)
            trend = median_filter(flux[ix], size=window, mode='reflect')
            ppm = 1e6 * (flux[ix] / trend - 1)
            # Only bright outliers are clipped so genuine deep dips survive.
            keep = ppm < np.median(ppm) + 7 * mad_sigma(ppm)
            t_blocks.append(t[ix][keep])
            f_blocks.append(ppm[keep])
        tq, fq = np.concatenate(t_blocks), np.concatenate(f_blocks)
        times.extend(tq)
        fluxes.extend(fq)
        quarters.extend(np.full(len(tq), quarter, dtype=int))
        metadata.append({'quarter': quarter, 'rawCadences': int(len(good)), 'finiteCleanCadences': int(good.sum()),
                         'retainedCadences': len(fq), 'scatterPpm': round(mad_sigma(fq), 1),
                         'startBkjd': round(tq[0], 7), 'endBkjd': round(tq[-1], 7), 'file': file.name})
    order = np.argsort(times)
    return np.asarray(times)[order], np.asarray(fluxes)[order], np.asarray(quarters)[order], metadata, total


def centered_time(t, period, epoch):
    return (t - epoch + 0.5 * period) % period - 0.5 * period


def available(t, signals):
    keep = np.ones(len(t), dtype=bool)
    for s in signals:
        keep &= np.abs(centered_time(t, s['periodDays'], s['epochBkjd'])) > s['maskHalfWidthDays']
    return keep


def period_search(t, flux, grid):
    model = BoxLeastSquares(t, flux, dy=mad_sigma(flux))
    power = model.power(grid, SEARCH_DURATIONS, objective='snr', oversample=4).power
    peak = grid[np.argmax(power)]
    # Local grid covers accumulated phase shifts of ±0.21 d over the mission.
    width = peak * 0.21 / np.ptp(t)
    local_grid = np.linspace(max(1, peak - width), min(30, peak + width), 171)
    best = model.power(local_grid, np.arange(0.045, 0.331, 0.005), objective='snr', oversample=16)
    i = np.argmax(best.power)
    period, duration, epoch = best.period[i], best.duration[i], best.transit_time[i]
    epoch += np.ceil((t[0] - epoch) / period) * period
    signal = {'periodDays': float(period), 'epochBkjd': float(epoch), 'durationHours': float(duration * 24),
              'maskHalfWidthDays': float(duration + 0.06), 'searchSnr': float(best.power[i])}
    # Preserve the highest peak in each logarithmic interval for display.
    chunks = np.array_split(np.arange(len(grid)), min(len(grid), 1600))
    peaks = [a[np.argmax(power[a])] for a in chunks]
    spec = {'points': np.column_stack((grid[peaks].round(7), power[peaks].round(3))).tolist(),
            'localPoints': np.column_stack((local_grid.round(8), best.power.round(3))).tolist(),
            'trialCount': len(grid), 'retainedCadences': len(t), 'peak': float(best.power[i])}
    return signal, spec


def validate(t, f, s):
    period, epoch, dur = s['periodDays'], s['epochBkjd'], s['durationHours'] / 24
    phase = centered_time(t, period, epoch)
    inside = np.abs(phase) < dur / 2
    outside = ~inside
    contrast = np.mean(f[outside]) - np.mean(f[inside])
    error = mad_sigma(f[outside]) * np.sqrt(1 / sum(inside) + 1 / sum(outside))
    # Independently estimate each observed event against its nearby baseline.
    local = (np.abs(phase) >= dur) & (np.abs(phase) < min(3 * dur, period / 2))
    cycles = np.rint((t - epoch) / period).astype(int)
    cycles -= cycles.min()
    totals = [np.bincount(cycles, weights=v, minlength=cycles.max() + 1)
              for v in (inside, local, inside * f, local * f)]
    n_in, n_local, sum_in, sum_local = totals
    covered = (n_in >= max(2, int(np.ceil(dur / CADENCE_DAYS * 0.4)))) & (n_local >= 5)
    with np.errstate(invalid='ignore', divide='ignore'):
        depths = (sum_local / n_local - sum_in / n_in)[covered]
    cycle_numbers = np.unique(np.rint((t - epoch) / period).astype(int)).min() + np.where(covered)[0]
    centers = epoch + cycle_numbers * period
    middle = (t[0] + t[-1]) / 2
    checks = {}
    for label, subset in [('odd', cycle_numbers % 2 == 0), ('even', cycle_numbers % 2 != 0),
                          ('firstHalf', centers < middle), ('secondHalf', centers >= middle)]:
        d = depths[subset]
        checks[label + 'EventCount'] = int(len(d))
        checks[label + 'DepthPpm'] = round(np.mean(d), 2) if len(d) else None
        checks[label + 'DepthErrorPpm'] = round(np.std(d, ddof=1) / np.sqrt(len(d)), 2) if len(d) > 1 else None
    checks['splitAtBkjd'] = round(middle, 7)
    plausible = (contrast / error >= 9 and len(depths) >= 6 and all(
        checks[k + 'DepthErrorPpm'] is not None and checks[k + 'DepthPpm'] > 3 * checks[k + 'DepthErrorPpm']
        for k in ['firstHalf', 'secondHalf']))
    limits = np.linspace(-3 * dur, 3 * dur, 81)
    n, _ = np.histogram(phase, bins=limits)
    sums, _ = np.histogram(phase, bins=limits, weights=f)
    avg = np.divide(sums, n, out=np.zeros_like(sums), where=n > 0)
    phase_curve = np.column_stack(((limits[1:] + limits[:-1]) / 2, avg))[n > 0]
    base = np.mean(f[outside])
    box = [[-3 * dur, base], [-dur / 2, base], [-dur / 2, base - contrast],
           [dur / 2, base - contrast], [dur / 2, base], [3 * dur, base]]
    return {'depthPpm': round(contrast, 2), 'snr': round(contrast / error, 2), 'formalDepthErrorPpm': round(error, 2),
            'transitCount': int(len(depths)), 'inTransitCadences': int(sum(inside)), 'checks': checks,
            'phaseCurve': [[round(x, 7), round(y, 2)] for x, y in phase_curve], 'phaseCounts': n[n > 0].tolist(),
            'modelCurve': [[round(x, 7), round(y, 2)] for x, y in box], 'passesChecks': bool(plausible)}


def run(folder, output):
    t, f, q, quarters, total = load_curves(folder)
    baseline = np.ptp(t)
    # Log-P sampling limits worst adjacent-trial drift over the whole baseline
    # to the shortest trial duration. The nearest trial is at most half as far.
    count = int(np.ceil(np.log(30) * baseline / min(SEARCH_DURATIONS))) + 1
    grid = np.geomspace(1, 30, count)
    signals, spectra, rejected = [], [], None
    print(f'{len(t)} retained cadences over {baseline:.1f} days; {count} trial periods per pass.', flush=True)
    for i in range(5):
        keep = available(t, signals)
        signal, spectrum = period_search(t[keep], f[keep], grid)
        signal['id'] = f'S{i + 1}'
        spectrum['iteration'] = i + 1
        assessment = validate(t[keep], f[keep], signal)
        valid = assessment['passesChecks']
        spectrum['accepted'] = valid
        spectra.append(spectrum)
        print(f"Pass {i + 1}: {signal['periodDays']:.8f} d, {assessment['depthPpm']} ppm, "
              f"S/N {assessment['snr']}, accepted={valid}", flush=True)
        if not valid:
            rejected = {**signal, 'checks': assessment['checks'], 'snr': assessment['snr']}
            break
        signals.append(signal)
    for signal in signals:
        keep = available(t, [other for other in signals if other is not signal])
        signal.update(validate(t[keep], f[keep], signal))
    result = {'target': 'Kepler-18', 'status': 'complete', 'summary': {'cadences': len(t), 'rawCadences': total,
              'quarters': [x['quarter'] for x in quarters], 'timeStart': round(t[0], 7), 'timeEnd': round(t[-1], 7),
              'baselineDays': round(baseline, 6), 'cadenceMinutes': 29.4244, 'scatterPpm': round(mad_sigma(f), 2)},
              'quarterDetails': quarters, 'signals': signals, 'periodograms': spectra, 'residualCandidate': rejected,
              'method': {'code': 'analyze.py', 'astropyVersion': astropy.__version__, 'timeUnit': 'BKJD = BJD_TDB − 2454833',
                         'fluxUnit': 'ppm relative to local running median', 'periodRangeDays': [1, 30],
                         'coarseDurationDays': SEARCH_DURATIONS.tolist(), 'coarseTrialPeriods': count,
                         'quality': 'Finite positive PDCSAP_FLUX and finite TIME, SAP_QUALITY == 0.',
                         'detrending': 'Separate quarters and gaps >0.5 d, reject segments <35 samples, divide by a reflected 97-cadence running median (shorter odd window on short segments), clip bright excursions above median +7 MAD sigma.',
                         'search': 'Astropy unweighted BLS depth S/N using per-pass robust scatter. Logarithmic period grid, then a dense local grid with 0.045–0.330 d box durations. Sequentially exclude ±(fitted box duration + 0.06 d) around each predicted transit.',
                         'checks': 'Event depths use in-box mean subtracted from the local mean at 1–3 box durations on either side. Require ≥40% transit coverage with at least 2 cadences and 5 baseline cadences. Error bars are across-event standard errors. First predicted event is odd.',
                         'acceptance': 'Stop when formal box S/N <9, fewer than six adequately covered events, or either time half has event depth ≤3 standard errors. Maximum five passes. This heuristic does not estimate a false-alarm probability.',
                         'signalMeasurement': 'Final folded bins and unweighted box depths exclude all other accepted signal masks. Box durations describe effective fitted widths and are not first-to-fourth-contact durations. The per-cadence S/N assumes white noise.',
                         'spectrum': 'For display, each of 1600 log-period intervals retains its maximum coarse-grid S/N. Local points are uncompressed.'},
              'lightCurve': [[round(x, 7), round(y, 1)] for x, y in zip(t, f)]}
    with output.open('w') as fp:
        json.dump(result, fp, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('data'))
    parser.add_argument('--output', type=Path, default=Path('results.json'))
    args = parser.parse_args()
    run(args.data, args.output)
