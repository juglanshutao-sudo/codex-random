"""Condition-number and nonzero-threshold probes on exactly the same input symbols."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from receiver import Transmission, qpsk
symbols = qpsk(32,19)
print("echo, min_abs_H, usable, masked, alignment_EVM, early_EVM, boundary_CFO_span")
for echo in (0.99, 1-3e-9, 1-1e-9, 1.0):
    tx = Transmission(symbols,8,[(0,1),(4,echo)])
    safe = tx.observe(0,0).metrics
    early = tx.observe(-5,0).metrics
    gaps = [tx.observe(-5,cfo).metrics["boundary_residual"] for cfo in (-.25,0,.05,.25)]
    print(echo, min(abs(tx.h)),safe['usable_bins'],safe['masked_bins'] or '-',safe['evm_timing'],early['evm_timing'],np.ptp(gaps))
