"""Regenerate the quoted-field certificate and exercise successful and failing verification."""
from argparse import ArgumentParser
import json
from pathlib import Path
import string
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
PAIR = [ROOT / 'examples' / f'quoted.{side}.peg' for side in ('old', 'new')]
PROJECTION = ['--public', 'Field,Text,Esc']


def run(args, code=0):
    r = subprocess.run([sys.executable, '-B', str(ROOT / 'witness.py'), args[0], *PAIR, *args[1:]],
                       text=True, capture_output=True)
    if r.returncode != code:
        raise RuntimeError(f'unexpected exit {r.returncode}: {r.stdout}{r.stderr}')
    return r.stdout + r.stderr


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('certificate', type=Path, help='large certificate destination')
    destination = parser.parse_args().certificate
    big = '"\\' + string.ascii_letters + string.digits
    print('Header quoted-field example, Python', sys.version.split()[0])
    print(run(['cover', '--alphabet', big, '--max-length', '6', *PROJECTION, '--json', destination]), end='')
    print(run(['verify-cover', destination]), end='')
    with TemporaryDirectory() as tmp:
        small, forged = (Path(tmp) / name for name in ('small.json', 'forged.json'))
        common = ['--alphabet', '"\\abcdefgh', '--max-length', '4', *PROJECTION]
        t0 = perf_counter()
        run(['compare', *common])
        t1 = perf_counter()
        run(['cover', *common, '--json', small])
        t2 = perf_counter()
        print('10 symbols, length 0..4, one wall-clock sample including CLI startup')
        print(f'  ordinary enumeration {t1-t0:.3f}s; character classes {t2-t1:.3f}s')
        print(run(['verify-cover', small, '--expand']), end='')
        bad = json.loads(small.read_text())
        bad['levels'][3]['differences']['removed'] += 1
        forged.write_text(json.dumps(bad))
        print('One weighted level count altered, expected exit 1')
        print(run(['verify-cover', forged], code=1), end='')
        print('Length-two bound')
        print(run(['cover', '--alphabet', big, '--max-length', '2', *PROJECTION, '--json', small]), end='')
    print('Tree inspection, escaped a')
    print(run(['inspect', '"\\a"', *PROJECTION]).split('Projected result:')[-1].strip())


if __name__ == '__main__':
    main()
