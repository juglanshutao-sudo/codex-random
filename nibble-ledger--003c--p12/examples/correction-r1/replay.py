"""Replay the simulated R03 correction through Nibble Ledger's public CLI."""
import argparse
import csv
import hashlib
import subprocess
import sys
from decimal import Decimal
from pathlib import Path


CASE = Path(__file__).resolve().parent
PROJECT = CASE.parent.parent
SOURCE_ROWS = (
    '523031 03780A D101 00020F FE',
    '523032 00000D D102 00000F FC',
    '523033 17845B CAFE 00125F 80',
    '523034 03117E 11FE 00007F 7F',
)
HEADER = ['record', 'record_hex', 'amount', 'units']
UNITS = ['20', '0', '125', '7']
BEFORE_AMOUNTS = ['37.80', '-0.00', '-178.45', '31.17']
AFTER_AMOUNTS = ['37.80', '-0.00', '-187.45', '31.17']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def ledger(mode, source, destination, expected=0):
    command = [sys.executable, '-B', str(PROJECT / 'ledger.py'), mode,
               str(PROJECT / 'examples/layout.json'), str(source), str(destination)]
    result = subprocess.run(command, capture_output=True, text=True)
    detail = result.stderr.strip()
    require(result.returncode == expected,
            f'{mode} {source.name} returned {result.returncode}, expected {expected}: {detail}')
    if expected == 0:
        require(destination.is_file(), f'{mode} reported success without creating {destination.name}')
    print(f'{mode} {source.name} -> {destination.name}: exit {result.returncode} ({detail})')
    return detail


def check_table(path, binary, amounts):
    with path.open(encoding='utf-8', newline='') as src:
        table = csv.DictReader(src, strict=True)
        require(table.fieldnames == HEADER, f'unexpected columns in {path.name}')
        rows = list(table)
    require(len(rows) == 4, f'{path.name} must contain exactly four records')
    for i, row in enumerate(rows):
        raw = binary[i * 12:(i + 1) * 12]
        expected = [str(i + 1), raw.hex().upper(), amounts[i], UNITS[i]]
        require(row == dict(zip(HEADER, expected)), f'unexpected data in {path.name}, record {i + 1}')
    return rows


def write_table(path, rows):
    with path.open('x', encoding='utf-8', newline='') as dst:
        writer = csv.DictWriter(dst, fieldnames=HEADER, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def check_patch(before, after):
    require(len(before) == len(after) == 48, 'expected two complete 48-byte batches')
    changes = [(i, x, y) for i, (x, y) in enumerate(zip(before, after)) if x != y]
    require(changes == [(27, 0x17, 0x18), (28, 0x84, 0x74)], f'unexpected byte changes: {changes}')
    require(after[27:30] == bytes.fromhex('18 74 5B'), 'R03 packed bytes must be 18 74 5B')
    amount_signs = [after[i] & 0x0F for i in (5, 17, 29, 41)]
    unit_signs = [after[i] & 0x0F for i in (10, 22, 34, 46)]
    require(amount_signs == [0xA, 0xD, 0xB, 0xE], 'historical amount sign changed')
    require(unit_signs == [0xF] * 4, 'unsigned units sign changed')


def replay(out):
    before_path = CASE / 'before.bin'
    before = before_path.read_bytes()
    require(before == bytes.fromhex(' '.join(SOURCE_ROWS)), 'input differs from the four hand-specified rows')
    # An already populated directory must never provide outputs from a previous run.
    out.mkdir(exist_ok=False)
    decoded = out / 'decoded.csv'
    correction = out / 'corrected.csv'
    after_path = out / 'after.bin'
    reopened = out / 'reopened.csv'
    invalid = out / 'invalid.csv'

    ledger('decode', before_path, decoded)
    original_rows = check_table(decoded, before, BEFORE_AMOUNTS)
    original_total = sum(Decimal(row['amount']) for row in original_rows)
    corrected_rows = [row.copy() for row in original_rows]
    credit = Decimal(corrected_rows[2]['units']) * Decimal('1.50') - Decimal('0.05')
    require(credit == Decimal('187.45'), 'quantity and credit memo do not reconcile')
    corrected_rows[2]['amount'] = format(-credit, '.2f')  # R03 only; record_hex stays original.
    write_table(correction, corrected_rows)
    require(correction.read_bytes() == (CASE / 'corrected.csv').read_bytes(),
            'operator edit differs from supplied corrected.csv')
    ledger('encode', correction, after_path)
    after = after_path.read_bytes()
    check_patch(before, after)
    require(after == (CASE / 'after.bin').read_bytes(), 'binary differs from supplied after.bin')

    ledger('decode', after_path, reopened)
    reopened_rows = check_table(reopened, after, AFTER_AMOUNTS)
    after_total = sum(Decimal(row['amount']) for row in reopened_rows)
    units = sum(int(row['units']) for row in reopened_rows)
    require(original_total == Decimal('-109.48') and after_total == Decimal('-118.48')
            and after_total - original_total == Decimal('-9.00') and units == 152,
            'batch totals differ from the independent control totals')
    print(f'amount {original_total} -> {after_total} (delta {after_total - original_total}), units {units}')
    print('bytes changed (zero-based): 27 17->18, 28 84->74; 46 other bytes identical')
    print('amount signs A D B E; units signs F F F F; R02 remains -0.00')

    # R01 would change if a failed write leaked a partial record.
    rejected_rows = [row.copy() for row in corrected_rows]
    rejected_rows[0]['amount'] = '38.80'
    rejected_rows[3]['amount'] = '31.171'
    write_table(invalid, rejected_rows)
    error = ledger('encode', invalid, after_path, expected=2)
    require('record 4' in error and 'amount' in error and 'fractional digits' in error,
            'expected a record 4 amount precision error')
    require(after_path.read_bytes() == after, 'failed encode changed the corrected output')
    require(before_path.read_bytes() == before, 'replay modified the source fixture')
    print('rejected edit preserved the complete previous output')
    print(f'before.bin SHA-256 {sha256(before)}')
    print(f'after.bin  SHA-256 {sha256(after)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir', type=Path, help='new directory in an existing parent')
    args = parser.parse_args()
    try:
        replay(args.output_dir)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(1, f'replay: {error}\n')
