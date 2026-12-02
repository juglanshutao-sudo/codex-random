"""Compare the complete public AWS COBPACK data pair to the actual CLI."""
import csv
import filecmp
import hashlib
import subprocess
import sys
import tempfile
import urllib.request
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REVISION = '5fc427629e51b87d4c6310860cac6f93c0eb756c'
SOURCES = {
    'COBPACK.OUTFILE.txt': (13392000, 'b49d8eb7d8e3dfb0722f3e7d9de1666890e00a74'),
    'COBPACK.ASCII.txt': (16445123, '46c5e7b8c69beeaac0cda45e550a2a22811cc720'),
}


def download(path):
    size, expected = SOURCES[path.name]
    url = (f'https://raw.githubusercontent.com/aws-samples/mainframe-data-utilities/'
           f'{REVISION}/sample-data/{path.name}')
    digest = hashlib.sha1(f'blob {size}\0'.encode())
    with urllib.request.urlopen(url, timeout=60) as response, path.open('wb') as out:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            out.write(chunk)
    if path.stat().st_size != size or digest.hexdigest() != expected:
        raise ValueError(f'upstream fixture mismatch: {path.name}')


AWS_FIELDS = [f'{kind}_{digits}' for digits in (4, 9, 18) for kind in ('unsigned', 'signed')]


def check_header(header):
    if header != ['record', 'record_hex', *AWS_FIELDS]:
        raise ValueError(f'expected AWS reference fields {AWS_FIELDS}, got {header}')


def verify(binary, oracle, temp):
    rows = temp / 'rows.csv'
    rebuilt = temp / 'rebuilt.bin'
    cmd = [sys.executable, '-B', str(ROOT / 'ledger.py')]
    layout = str(ROOT / 'examples/aws-layout.json')
    subprocess.run([*cmd, 'decode', layout, binary, rows], check=True)
    count = 0
    comparisons = 0
    with rows.open(newline='') as table, oracle.open('rt', encoding='ascii') as reference:
        reader = csv.DictReader(table)
        check_header(reader.fieldnames)
        for count, (row, expected) in enumerate(zip_longest(reader, reference), 1):
            if row is None or expected is None:
                raise ValueError(f'different input lengths at record {count}')
            cells = expected.rstrip('\r\n').split('|')[9:15]
            if len(cells) != 6:
                raise ValueError(f'reference record {count} is missing fields')
            for name, original in zip(AWS_FIELDS, cells):
                comparisons += 1
                if int(row[name]) != int(original):
                    raise ValueError(f'record {count}, {name}: {row[name]} != {original}')
    if count != 89280:
        raise ValueError(f'expected 89280 AWS records, got {count}')
    subprocess.run([*cmd, 'encode', layout, rows, rebuilt], check=True)
    if not filecmp.cmp(binary, rebuilt, shallow=False):
        raise ValueError('reconstructed bytes differ')
    print(f'{count} records, {comparisons} packed values agree numerically, '
          f'{binary.stat().st_size} bytes restored exactly')


if __name__ == '__main__':
    if len(sys.argv) not in (1, 3):
        sys.exit('usage: python3 -B verify_aws.py [COBPACK.OUTFILE.txt COBPACK.ASCII.txt]')
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        if len(sys.argv) == 3:
            binary, oracle = map(Path, sys.argv[1:])
        else:
            binary, oracle = (tmp / name for name in SOURCES)
            download(binary)
            download(oracle)
        verify(binary, oracle, tmp)
