"""V0 probe with a long stationary series and direct lag slicing."""
import csv
import sys

import numpy as np
from scipy.signal import lfilter


def main():
    rng = np.random.default_rng(702)
    n, rho, amplitude, noise = 100_000, 0.9, 0.55, 0.5
    innovations = rng.normal(scale=np.sqrt(1 - rho**2), size=n + 6)
    innovations[0] = rng.normal()
    history = lfilter([1], [1, -rho], innovations)
    x = history[6:]
    y = history[2:-4] + amplitude * history[:-6] + noise * rng.normal(size=n)
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['lag','raw_observed','raw_population','oracle_observed','oracle_population'])
    for lag in range(13):
        row = [lag]
        for a in [0, rho]:
            xx, yy = x[1:] - a*x[:-1], y[1:] - a*y[:-1]
            observed = np.corrcoef(xx[12-lag:len(xx)-lag], yy[12:])[0,1]
            def gamma(k):
                return (1+a*a)*rho**abs(k) - a*(rho**abs(k-1) + rho**abs(k+1))
            cov = gamma(lag-4) + amplitude*gamma(lag-6)
            vy = (1+amplitude**2)*gamma(0) + 2*amplitude*gamma(2) + noise**2*(1+a*a)
            row.extend([f'{observed:.8f}', f'{cov/np.sqrt(gamma(0)*vy):.8f}'])
        writer.writerow(row)


if __name__ == '__main__':
    main()
