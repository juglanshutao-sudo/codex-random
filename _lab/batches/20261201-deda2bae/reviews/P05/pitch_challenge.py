"""Run from a reviewed project directory; put regenerated PNG/JSON in output_dir."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from math import ceil, floor
from pathlib import Path
import subprocess
import sys

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir', type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with Image.open('samples/commons.png') as original:
        gray = original.convert('L')
    # Independently extracted at the midpoints of the known 190px / 95-module barcode.
    modules = [gray.getpixel((21 + 2*i, 42)) for i in range(95)]
    for pitch in map(Fraction, ('1.5', '1.51', '1.6', '1.75')):
        outcomes = Counter()
        failures = []
        for phase in range(20):
            start = 30 + Fraction(phase, 20)
            width = ceil(start + pitch*95 + 30)
            values = []
            for x in range(width):
                m = floor((x + Fraction(1,2) - start)/pitch)
                values.append(modules[m] if 0 <= m < 95 else 255)
            fixture = Image.frombytes('L', (width, 32), bytes(values)*32)
            prefix = f'pitch-{float(pitch):g}-phase-{phase:02d}'
            png, report = (args.output_dir/(prefix+ext) for ext in ('.png', '.json'))
            fixture.save(png)
            command = [sys.executable, 'stripecheck.py', str(png), '--rows', '16', '--json', str(report)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode not in (0, 1):
                raise RuntimeError(run.stderr)
            data = json.loads(report.read_text())
            row = data['rows'][0]
            outcomes[data['status']] += 1
            if row.get('decoded') != '6005809655035':
                failures.append((phase,row['issues']))
        print('X',float(pitch), dict(outcomes),'bad phase/20 and issues',failures)


if __name__ == '__main__':
    main()
