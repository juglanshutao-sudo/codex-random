"""Print every condition of the preregistered 128-chain variance comparison."""
import argparse
import csv
import itertools
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from thermostat import SCHEMES, study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chains-out', type=Path, help='save original per-chain moments as CSV')
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['scheme','gamma','step','observable','burn_deficit','ESS_of_512',
                     'stationary_sd_of_chain_mean','empirical_sd_of_chain_mean','empirical_over_predicted'])
    raw = []
    for scheme, gamma, h in itertools.product(SCHEMES, (.08, 2.), (.08, 1., 1.99)):
        row = study(scheme, mass=1., k=1., thermal=1., gamma=gamma, h=h,
                    seed=42004, chains=128, burn=4096, steps=512)
        chain_moments = row['chain_moments_q2_p2_qp']
        raw.extend([scheme, gamma, h, idx, *moments] for idx, moments in enumerate(chain_moments))
        for i, name in enumerate(('q2','p2')):
            theo = row['stationary_chain_mean_sd_q2_p2'][i]
            obs = np.std(np.asarray(chain_moments)[:,i], ddof=1)
            metrics = [row['burn_max_fractional_cov_deficit'], row['stationary_effective_frames_q_p'][i],
                       theo, obs, obs/theo]
            writer.writerow([scheme, gamma, h, name, *(f'{value:.10g}' for value in metrics)])
    if args.chains_out:
        with args.chains_out.open('w', newline='', encoding='utf-8') as stream:
            chain_writer = csv.writer(stream, lineterminator='\n')
            chain_writer.writerow(['scheme','gamma','step','chain','q2','p2','qp'])
            chain_writer.writerows(raw)


if __name__ == '__main__':
    main()
