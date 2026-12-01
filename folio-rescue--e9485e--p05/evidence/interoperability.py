"""Run every supported good-object version through bagit-python and the OCFL reference oracle."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import bagit

PROJECT = Path(__file__).resolve().parents[1]


def tree(root):
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixtures', type=Path, help='checkout of OCFL/fixtures')
    parser.add_argument('ocfl', help='path to installed ocfl-object.py')
    args = parser.parse_args()
    rows = []
    with TemporaryDirectory() as temp:
        parent = Path(temp)
        for edition in ('1.0','1.1'):
            for obj in sorted((args.fixtures/edition/'good-objects').iterdir()):
                inv = json.loads((obj/'inventory.json').read_bytes())
                for key in inv['versions']:
                    output, reference = parent/'bag', parent/'oracle'
                    cmd = [sys.executable, str(PROJECT/'rescue.py'), 'restore', str(obj),
                           str(output), '--version', key]
                    subprocess.run(cmd, check=True, capture_output=True)
                    subprocess.run([sys.executable, args.ocfl, 'extract', '--objdir', str(obj),
                                    '--objver', key, '--dstdir', str(reference)], check=True, capture_output=True)
                    assert tree(output/'data') == tree(reference), (obj, key)
                    assert bagit.Bag(str(output)).validate(), (obj, key)
                    rows.append({'edition':edition, 'fixture':obj.name, 'version':key,
                                 'paths':len(tree(reference))})
                    shutil.rmtree(output)
                    shutil.rmtree(reference)
    print(json.dumps({'validator':'bagit '+bagit.VERSION,'all_bags_valid':True,
                      'reference_version_bytes_match':True,'cases':rows}, indent=2))


if __name__ == '__main__':
    main()
