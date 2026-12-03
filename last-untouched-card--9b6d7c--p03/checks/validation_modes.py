"""Exercise a deliberately wrong independent oracle in both interpreter modes."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

PROJECT = Path(__file__).resolve().parents[1]
BROKEN_ORACLE = """
from pathlib import Path
import sys
import experiment
experiment.partitions_of_word = lambda t, k: 0
experiment.run(Path(sys.argv[1]))
"""


def run():
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['mode', 'valid_tables_matching_v1', 'injected_exit', 'detected_n',
                     'detected_t', 'new_tables_after_failure', 'success_receipt_after_failure'])
    with tempfile.TemporaryDirectory() as tmp:
        for mode, flags in [('normal', []), ('optimized', ['-O'])]:
            command = [sys.executable, '-B', *flags]
            good = Path(tmp)/mode/'valid'
            bad = Path(tmp)/mode/'broken'
            subprocess.run([*command, 'experiment.py', '--out', str(good)], check=True,
                           stdout=subprocess.PIPE, cwd=PROJECT)
            baseline = PROJECT/'evidence'/'sweep'
            names = sorted(file.name for file in baseline.glob('*.csv'))
            if len(names) != 5 or any((good/name).read_bytes() != (baseline/name).read_bytes()
                                      for name in names):
                raise ValueError(f'{mode}: 正常结果未能复现冻结表')
            failure = subprocess.run([*command, '-c', BROKEN_ORACLE, str(bad)], text=True,
                                     capture_output=True, cwd=PROJECT)
            new_tables = len(list(bad.glob('*.csv')))
            success_receipt = '独立公式已逐项核对' in failure.stdout
            if (failure.returncode == 0 or '逐排列独立计数核对失败 (n=2, t=0)' not in failure.stderr
                    or new_tables or success_receipt):
                raise ValueError(f'{mode}: 错误公式未被准确拦截')
            writer.writerow([mode, len(names), failure.returncode, 2, 0, new_tables, int(success_receipt)])


if __name__ == '__main__':
    run()
