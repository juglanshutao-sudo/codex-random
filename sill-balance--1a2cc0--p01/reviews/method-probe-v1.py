"""Read-only frozen-code probe. Run from the project directory with Python."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import BEDS, DEFAULT, compare, coordinates, fine_delta


def main():
    print("ref_cells,signal,paired_rel_error,centered_blank")
    for n in (256, 512, 1024, 2048):
        delta = fine_delta(DEFAULT, n, 8)
        rows, _ = compare(DEFAULT, delta, frames=8)
        print(n, rows[1]["signal"], rows[1]["relative_error"], rows[0]["background"], sep=",")
    print("bed,height,global_peak_x,left_max_abs_q,right_max_abs_q,right_peak_x")
    x = coordinates(64)
    for bed, height in BEDS:
        case = dict(DEFAULT, bed=bed, height=height)
        q = fine_delta(case, 1024, 8).reshape(64, -1).mean(axis=1)
        right = x >= 5
        print(bed, height, x[np.argmax(abs(q))], max(abs(q[~right])),
              max(abs(q[right])), x[right][np.argmax(abs(q[right]))], sep=",")


if __name__ == "__main__":
    main()
