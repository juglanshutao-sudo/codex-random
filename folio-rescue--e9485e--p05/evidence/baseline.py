"""Cross-check two existing tools on public fixtures; do not modify the fixtures."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('fixtures', type=Path, help='OCFL/fixtures checkout')
parser.add_argument('ocfl', type=Path, help='installed ocfl-object.py')
parser.add_argument('bagit', type=Path, help='installed bagit.py')
args = parser.parse_args()
fixtures = args.fixtures / '1.1'
book = fixtures / 'good-objects/spec-ex-full'
expected = fixtures / 'content/spec-ex-full/v2'


def call(program, *args):
    result = subprocess.run([sys.executable, str(program), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, (result.stdout + result.stderr).splitlines()[-1]


def extract(obj, dest):
    return call(args.ocfl, 'extract', '--objdir', obj,
                '--objver', 'v2', '--dstbag', dest)


def validate(dest):
    return call(args.bagit, '--validate', dest)


def identity(directory):
    return {p.relative_to(directory).as_posix():hashlib.sha512(p.read_bytes()).hexdigest()
            for p in sorted(directory.rglob('*')) if p.is_file()}


results = {}
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    target = work / 'bag'
    results['control_extract'] = extract(book, target)
    results['control_expected_match'] = identity(expected) == identity(target/'data')
    results['control_receive'] = validate(target)
    (target/'data/foo/bar.xml').write_bytes(b'x' * 272)
    results['after_transfer_corruption'] = validate(target)
    src = work / 'damaged'
    shutil.copytree(book, src)
    p = src / 'v2/content/foo/bar.xml'
    p.write_bytes(b'x' * p.stat().st_size)
    target2 = work/'from-corrupt-source'
    results['pre_transfer_corruption_extract'] = extract(src, target2)
    results['pre_transfer_corruption_receive'] = validate(target2)
    results['pre_transfer_corruption_expected_match'] = identity(expected) == identity(target2/'data')
    target3 = work/'percent-bag'
    (target3/'data').mkdir(parents=True)
    (target3/'data/leaf%name').write_bytes(b'a')
    (target3/'bagit.txt').write_text('BagIt-Version: 1.0\nTag-File-Character-Encoding: UTF-8\n')
    h=hashlib.sha256(b'a').hexdigest()
    (target3/'manifest-sha256.txt').write_text(f'{h}  data/leaf%25name\n')
    results['rfc_percent_escape_receive'] = validate(target3)
print(json.dumps(results, ensure_ascii=False, indent=2))
