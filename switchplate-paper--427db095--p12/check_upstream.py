"""Compare to a pinned KLE editor implementation and its published Apple layout.
Run with two files downloaded as described in README. No network activity here.
"""
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from plate import export

source, decoder = map(Path, sys.argv[1:])
assert hashlib.sha256(source.read_bytes()).hexdigest() == '496d6843d7d86e6264b175080766d7c68cc967c0ac3e483d928c703fccaa084a'
assert hashlib.sha256(decoder.read_bytes()).hexdigest() == "ca2c50035a3da6722b925fc1e6bf8d4b91c55fbf3a019ddb80242ec6ffbd604d"
js = """
const serial = require(process.argv[1]);
const raw = JSON.parse(require('fs').readFileSync(process.argv[2]));
console.log(JSON.stringify(serial.deserialize(raw).keys.map(
    k => [k.x+k.width/2, k.y+k.height/2, k.rotation_x, k.rotation_y, k.rotation_angle])));
"""
for example in [source, Path('examples/cluster.json')]:
    oracle = json.loads(subprocess.check_output(
        ['node','-e',js,str(decoder.resolve()),str(example.resolve())]))
    with tempfile.TemporaryDirectory() as directory:
        d = Path(directory)
        count, contacts, pages = export(example,d,19.05,14,14)
        with (d/'coordinates.csv').open() as f:
            records = list(csv.DictReader(f))
        assert count == len(oracle) == len(records)
        errors = []
        for (x,y,ox,oy,r), actual in zip(oracle,records):
            center = complex(ox,oy) + complex(x-ox,y-oy)*complex(math.cos(math.radians(r)),math.sin(math.radians(r)))
            errors.append(abs(center*19.05-complex(float(actual['x_mm']),float(actual['y_mm']))))
        max_err = max(errors)
        assert max_err < 0.000001
        print(f'{count} centers vs KLE editor: max error={max_err:.9f} mm | contacts={contacts} | sheets={pages}')
        print(json.loads((d/'report.json').read_text())['contacts'])
