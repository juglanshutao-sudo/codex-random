"""Build a deterministic archive containing 384 size-matched, irrelevant chips."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from make_demo import create

def study(program):
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        samples = work / 'inputs'
        create(samples)
        with zipfile.ZipFile(samples / 'clockj.zip') as child:
            width = len(child.read('boot.u2'))
        extra = 384
        with zipfile.ZipFile(samples / 'clock.zip', 'a', compression=zipfile.ZIP_DEFLATED) as parent:
            for i in range(extra):
                data = hashlib.shake_256(f'original spare chip {i}'.encode()).digest(width)
                parent.writestr(f'spare-{i:03}', data)
        command = [sys.executable, str(program), '--xml', 'inputs/list.xml', '--machine', 'clockj',
                   '--source', 'clockj=inputs/clockj.zip', '--source', 'clock=inputs/clock.zip', '--out', 'build']
        subprocess.run(command, cwd=work, check=True, capture_output=True)
        audit = json.loads((work / 'build/audit.json').read_text())
        return dict(irrelevant_chips=extra, irrelevant_uncompressed_bytes=extra*width,
                    archive_sha256=audit['archive_sha256'], scan=audit.get('scan'),
                    resolved=[(m['name'], m['match']) for m in audit['members']])

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--program', type=Path, default=Path(__file__).resolve().parents[1]/'clonezip.py')
    print(json.dumps(study(ap.parse_args().program.resolve()), indent=2))
