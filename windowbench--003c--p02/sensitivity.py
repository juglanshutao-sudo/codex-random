"""External-validity checks for the registered peak/valley decision rule."""
from collections import Counter
from itertools import product

import numpy as np

from experiment import LEVELS, OFFSETS, PHASES, SPACINGS, signal_pair
from pairs import passes, read_peaks
from spectral import N, TONES, magnitude, tone, window_tapers, write_table


def accepted(signal, null, window, first, spacing, level):
    def decision(samples):
        spectrum = magnitude(samples, window, 16)
        return passes(read_peaks(spectrum, 16, first, first + spacing), level, 3)
    pair_pass, null_pass = decision(signal), decision(null)
    return int(pair_pass), int(null_pass), int(pair_pass and not null_pass)


def sensitivity(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    changes = Counter()
    for name, window in window_tapers().items():
        for offset, spacing, level, phase in product(OFFSETS, SPACINGS, LEVELS, PHASES):
            flags = []
            for shift in (0, 1/32):
                at = offset + shift
                pair = signal_pair(at, spacing, level, phase)
                flags.append(accepted(pair, tone(TONES + at), window, TONES + at, spacing, level)[2])
            changes[name] += flags[0] != flags[1]
            rows.append((name, offset, spacing, level, phase, *flags))
    write_table(out / 'half_step.csv', ['window','offset','spacing','level_db','phase_deg',
                                       'registered','half_step'], rows)
    phase_rows = []
    w = window_tapers()['hann']
    for phase in range(360):
        values = accepted(signal_pair(.25, 2, 0, phase), tone(TONES + .25), w, TONES + .25, 2, 0)
        phase_rows.append((phase, *values))
    write_table(out / 'phase.csv', ['phase_deg','pair_pass','null_pass','net'], phase_rows)
    print(f'16× FFT half-grid shift: {dict(changes)}; Hann, 2 bins, equal level: '
          f'{sum(r[-1] for r in phase_rows)}/360 phases')


def noise_study(out):
    """Compare tapers on identical signal/noise, recording the null for each draw."""
    out.mkdir(parents=True, exist_ok=True)
    cases = ((2, 0), (3, -12), (4, -30), (8, -30))
    observations = []
    counts = Counter()
    for seed in range(96):
        rng = np.random.default_rng(20261200 + seed)
        offset = rng.uniform(0, .5)
        phase = rng.uniform(0, 360)
        # E[|z|²] = 1. The strong component has unit power in the time domain.
        noise = (rng.standard_normal(N) + 1j * rng.standard_normal(N)) / np.sqrt(2)
        for spacing, level in cases:
            pure = signal_pair(offset, spacing, level, phase)
            for snr in (10, 25, 40):
                disturbance = 10**(-snr/20) * noise
                null = tone(TONES + offset) + disturbance
                for name, window in window_tapers().items():
                    flags = accepted(pure + disturbance, null, window, TONES + offset, spacing, level)
                    observations.append((20261200+seed,name,spacing,level,snr,round(offset,12),
                                         round(phase,12),*flags))
                    for metric, value in zip(('pair','null','net'), flags):
                        counts[name,spacing,level,snr,metric] += value
    write_table(out / 'noise.csv', ['seed','window','spacing','level_db','strong_snr_db',
                'offset','phase_deg','pair_pass','null_pass','net'], observations)
    summary = [(name,spacing,level,snr,96,*(counts[name,spacing,level,snr,k]
                for k in ('pair','null','net')))
               for name in window_tapers() for spacing,level in cases for snr in (10,25,40)]
    write_table(out / 'noise_summary.csv', ['window','spacing','level_db','strong_snr_db','n',
                'pair_pass','null_pass','net'], summary)
    print(f'{len(observations)} paired readouts, 96 independent seeds per condition')
