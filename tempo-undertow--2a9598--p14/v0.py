"""Test whether a single accelerating clock can restart without a tempo jump."""
import json
from math import cos, log, pi
from pathlib import Path

def main():
    period = 12
    clock = 32 * log(2) / period
    rows = []
    for k in (-2, -1, 0):
        q = k + 1
        gain = max(0, cos(pi * q / 4)) ** 2
        rows.append(dict(outgoing=k, entering=k+1, end_hz=clock*2**k*2,
                         next_hz=clock*2**(k+1), seam_gain=gain))
    assert rows[1]['end_hz'] == rows[1]['next_hz']
    assert 2*clock != clock
    print(json.dumps(dict(period_s=period, single_clock_reset_hz=[2*clock,clock],
                          replacement_layers=rows), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
