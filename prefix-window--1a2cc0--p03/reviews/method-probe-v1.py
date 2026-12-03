"""Compare the geometric boundary residual with zero-forcing error close to a notch."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from receiver import Transmission, qpsk


def main():
    print("echo,offset,geometric_safe,usable,maxH_over_min_used_H,relative_spectral_gap,evm")
    for echo in (.99, 1-1e-8, 1-3e-9, 1-1.9e-9, 1):
        tx = Transmission(qpsk(32, 7), 8, ((0, 1), (4, echo)))
        condition = max(abs(tx.h))/min(abs(tx.h[tx.active]))
        for offset in (-4, -5):
            obs = tx.observe(offset, 0).metrics
            print(echo, offset, obs["safe_nominal"], obs["usable_bins"], condition,
                  obs["boundary_residual"], obs["evm_timing"], sep=",")


if __name__ == "__main__":
    main()
