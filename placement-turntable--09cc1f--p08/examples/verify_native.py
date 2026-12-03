"""Run KiCad and demonstrate rejection and recovery against fixed hand checkpoints."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
EX = BASE / 'examples'


def demo(destination):
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        subprocess.run(['sh', str(EX / 'export_native.sh'), str(stage)], check=True)
        cfg = json.loads((EX / 'profile.json').read_text())
        profile = stage / 'declared.json'
        args = [sys.executable, str(BASE / 'turntable.py'), str(stage / 'mm-negated.csv'),
                str(profile), '--out', str(destination), '--checkpoints', str(EX / 'triangle-checkpoints.json')]
        cases = [(False, 'component', False), (True, 'top', False), (True, 'component', True)]
        for bottom_negate_x, angle_view, should_pass in cases:
            cfg['bottom_negate_x'] = bottom_negate_x
            cfg['angle_view'] = angle_view
            profile.write_text(json.dumps(cfg))
            result = subprocess.run(args, capture_output=True, text=True)
            print(f'bottom_negate_x={bottom_negate_x} angle_view={angle_view}: exit={result.returncode} '
                  f'bundle_exists={destination.exists()}')
            print(result.stderr.strip())
            if should_pass:
                result.check_returncode()
                print((destination / 'cpl.csv').read_text(), end='')
            elif result.returncode != 2 or destination.exists() or 'D3' not in result.stderr:
                raise RuntimeError('unexpected result for misdeclared KiCad export')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='new bundle in an existing directory')
    args = parser.parse_args()
    if args.destination.exists():
        parser.error('destination exists; provide a new path')
    demo(args.destination)
