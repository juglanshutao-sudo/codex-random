"""Generate two scale-preserving paper patterns from planar roof heights."""
import argparse
from decimal import Decimal
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from geometry import ModelError, solve
from sheet import angle_gauge, sheet


def build(source,destination):
    def nonfinite(token):
        raise ModelError(f'Invalid non-finite number: {token}.')
    spec = json.loads(source.read_text(encoding='utf-8'), parse_float=Decimal, parse_constant=nonfinite)
    model = solve(spec)
    files = {f'face-{p["id"]}.svg':sheet(model,p) for p in model['panels']}
    files['angle-gauge.svg'] = angle_gauge(model)
    files['dimensions.json'] = (json.dumps(model,indent=2,allow_nan=False)+'\n').encode()
    if destination.exists():
        if destination.is_dir() and all((destination/name).is_file() and
                (destination/name).read_bytes()==data for name,data in files.items()):
            return model
        raise ModelError(f'{destination} exists with other contents. Choose a fresh output directory.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as staging:
        folder = Path(staging)/'new'
        folder.mkdir()
        for name,data in files.items():
            (folder/name).write_bytes(data)
        os.rename(folder,destination)
    return model


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',type=Path,help='JSON model definition in millimetres')
    p.add_argument('output',type=Path,help='output directory for two A4 patterns, angle gauge and measurements')
    args = p.parse_args()
    try:
        model = build(args.model,args.output)
    except (ValueError,OSError) as e:
        print(f'Cannot make pattern: {e}',file=sys.stderr)
        return 2
    print(f'Seam {model["true_mm"]:.3f} mm; print {model["true_mm"]/model["scale"]:.3f} mm at 1:{model["scale"]:g}.')
    print(f'{args.output}/face-A.svg, face-B.svg, angle-gauge.svg, dimensions.json')
    return 0


if __name__=='__main__':
    sys.exit(main())
