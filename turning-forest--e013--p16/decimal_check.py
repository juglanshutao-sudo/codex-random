"""Test decimal affine inputs through the stream protocol, including the V1 snapshot."""
import argparse
import subprocess
import sys
from pathlib import Path

MOD = 998244353


def cases():
    digits = '9' * 5000
    d = (pow(10, 5000, MOD) - 1) % MOD
    # Non-uniform digits and mixed signs on updates and query input.
    power = '1' + '0' * 12000
    t = pow(10, 12000, MOD)
    initial = f'1\n{digits} -{digits}\n'
    def affine(a, b, x):
        return f'AFFINE {a % MOD} {b % MOD} VALUE {(a * x + b) % MOD}\n'
    yield 'review-5000', initial + f'path 1 1 {digits}\n', 0, affine(d, -d, d), None
    yield ('set-and-negative-query-12001',
           f'1\n1 0\nset 1 -{power} +{digits}\npath 1 1 -{power}\n',
           0, 'OK\n' + affine(-t, d, -t), None)
    yield ('query-only-12001', f'1\n-5 2\npath 1 1 -{power}\n',
           0, affine(-5, 2, -t), None)
    yield ('existing-decimal-syntax',
           '1\n+１_２ -003\npath 1 1 -２_０\n', 0, affine(12, -3, -20), None)
    yield ('bad-initial-digit', '# batch\n1\n' + digits + 'e3 0\n', 2, '', 3)
    invalid = [f'path 1 1 {digits}x', 'set 1 2 _7', 'path 1 1 7_',
               'set 1 --1 2', 'set 1 3__4 2', 'path 1 1 +', 'cut 0 1']
    for i, row in enumerate(invalid):
        yield (f'invalid-{i+1}', f'1\n1 1\npath 1 1 2\n\n# edit\n{row}\n', 2,
               'AFFINE 1 1 VALUE 3\n', 6)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-stdin', action='store_true',
                        help='run the Python CLI source received on stdin')
    args = parser.parse_args()
    command = [sys.executable, '-B']
    if args.source_stdin:
        command += ['-c', sys.stdin.read()]
    else:
        command += [str(Path(__file__).with_name('forest.py'))]
    passed = total = 0
    for name, source, code, expected, error_line in cases():
        result = subprocess.run(command, input=source, text=True, capture_output=True)
        error_ok = (f'第 {error_line} 行：' in result.stderr
                    if error_line is not None else result.stderr == '')
        ok = result.returncode == code and result.stdout == expected and error_ok
        passed += ok
        total += 1
        print(f'{name}: exit={result.returncode} match={ok} stdout={result.stdout.strip()!r} '
              f'stderr={result.stderr.strip()[:160]!r}')
    print(f'passed={passed}/{total}')
    return int(total != passed)


if __name__ == '__main__':
    sys.exit(main())
