"""Compare exact same matrices in direct and content-reduced modes, including control."""
import csv
import platform
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check_volume import bareiss, check
from documents import digest
from volume import solve
from workloads import dense


def workloads():
    for n, bits, row_bits, col_bits in [(24, 12, 0, 0), (24, 12, 40, 0),
                                         (24, 12, 40, 24), (48, 8, 16, 16)]:
        core = dense(n, bits, 4601+n)
        row_scales = [((1 << row_bits) + 2*i+1) if row_bits else 1 for i in range(n)]
        col_scales = [((1 << col_bits) + 2*j+1) if col_bits else 1 for j in range(n)]
        a = [[x*row_scales[i]*col_scales[j] for j, x in enumerate(row)] for i,row in enumerate(core)]
        yield n,bits,row_bits,col_bits,a


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["python","n","core_bits","row_scale_bits","column_scale_bits","entry_bits",
                     "sha256","round","first","direct_seconds","factored_seconds",
                     "direct_primes","factored_primes"])
    for n,bits,rb,cb,a in workloads():
        truth = str(bareiss(a))
        for run in range(1,4):
            order = [False,True] if run % 2 else [True,False]
            results, elapsed = {}, {}
            for flag in order:
                start = time.perf_counter()
                results[flag] = solve(a, factor=flag)
                elapsed[flag] = time.perf_counter() - start
            for result in results.values():
                assert result["determinant"] == truth and check(a,result)["verified"]
            writer.writerow([platform.python_version(),n,bits,rb,cb,max(x.bit_length() for r in a for x in r),
                             digest(a),run,"direct" if run % 2 else "factored",
                             f"{elapsed[False]:.6f}",f"{elapsed[True]:.6f}",
                             *(len(results[f]["prime_residues"]) for f in (False,True))])


if __name__ == "__main__":
    main()
