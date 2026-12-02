"""Reproducible script helpers. Production code does not import this module."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def fixture(label, size):
    return b''.join(hashlib.sha256((label + ':' + str(i)).encode()).digest()
                    for i in range((size + 31) // 32))[:size]


def cli(*args, env=None, expected=0):
    command = [sys.executable, '-m', 'boundary_vault', *map(str, args)]
    p = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
    if p.returncode != expected:
        raise RuntimeError(f'{command!r}\nexit={p.returncode}\n{p.stdout}\n{p.stderr}')
    report = json.loads(p.stdout) if p.stdout else None
    return report, p


def work_parent():
    directory = ROOT / 'evidence/work'
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=True, indent=2, sort_keys=True) + '\n')


def sha(data):
    return hashlib.sha256(data).hexdigest()
