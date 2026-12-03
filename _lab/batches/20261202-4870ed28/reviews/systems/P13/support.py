"""Common, read-only CLI harness for the four systems reviews."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

VERSION = '5781478bd8069e9e9443bf4ad22f028f373effce'
TREES = {
    'P13': ('eviction-atlas', '580772ae52e4c3559ea17cabeda2ab35bee6d534'),
    'P14': ('wedge-notebook', 'dd66e08eed410b07f0de29ed2ce0e150a3008f10'),
    'P15': ('series-foundry', '5babfc71cac3f6acef95844cf638e3b003610865'),
    'P16': ('stack-frequency', 'c3bf1442f3766885fd0e2657d7abc183461decbd'),
}

def object_id(kind, body):
    return hashlib.sha1(kind + b' ' + str(len(body)).encode() + b'\0' + body).digest()

def directory_id(path):
    records = []
    for child in path.iterdir():
        if child.name in ('__pycache__', '.pytest_cache'):
            continue
        directory = child.is_dir()
        if directory:
            mode, oid = b'40000', directory_id(child)
        else:
            mode = b'100755' if child.stat().st_mode & 0o111 else b'100644'
            oid = object_id(b'blob', child.read_bytes())
        name = child.name.encode()
        records.append((name + (b'/' if directory else b''), mode + b' ' + name + b'\0' + oid))
    return object_id(b'tree', b''.join(rec for _, rec in sorted(records)))

def setup(here):
    slug, original = TREES[here.name]
    base = here/'.frozen'
    if not base.exists():
        base = here.parents[5]/(slug+'--4870ed28--'+here.name.lower())
    source = Path(os.environ.get('REVIEW_SOURCE', base)).resolve()
    expected = os.environ.get('REVIEW_TREE', original)
    actual = directory_id(source).hex()
    assert actual == expected, (actual, expected)
    print(here.name, 'reviewer=/root/review_systems', 'batch=20261202-4870ed28', 'python='+platform.python_version())
    print('source='+os.environ.get('REVIEW_VERSION', VERSION), 'tree='+actual, flush=True)
    return source

def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')

def cli(source, *args, stdin=None, transcript=True):
    run = subprocess.run([sys.executable, '-B', *map(str, args)], cwd=source, input=stdin,
                         capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    if transcript:
        print('$ python -B', *[Path(v).name if isinstance(v, Path) else v for v in args], '→', run.returncode)
        if run.stderr:
            print(run.stderr.strip().replace(str(source),'<project>'))
    return run
