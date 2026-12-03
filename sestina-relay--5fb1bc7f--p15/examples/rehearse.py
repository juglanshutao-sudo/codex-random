#!/usr/bin/env python3
"""Exercise the public CLI in a fresh directory and print its complete transcript."""
from pathlib import Path
import subprocess
import sys
from shlex import join
ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / 'examples'


def call(*args, success=True):
    cmd = [sys.executable, str(ROOT / 'relay.py'), *map(str, args)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    print('$', join(['python', 'relay.py', *[str(x).replace(str(EX) + '/', 'examples/') for x in args]]))
    print(p.stdout + p.stderr, end='')
    if p.returncode != (0 if success else 2):
        raise SystemExit('unexpected exit ' + str(p.returncode))
    return p.stdout


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('用法：python examples/rehearse.py 新输出目录')
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=False)
    session = out / 'session.json'
    call('merge', EX/'baseline.json', session, EX/'kit.json', EX/'nell.json')
    call('publish', session, out/'premature', success=False)
    call('resolve', session, 'I.1', '--editor', 'Nell Ward', '--author', 'Kit Vale')
    call('undo', session)
    for k in ('word.A', 'I.1', 'envoi.profile', 'VII.1'):
        call('resolve', session, k, '--editor', 'Nell Ward', '--author', 'Nell Ward')
    call('status', session)
    for k, text in {'II.2': 'it used to lift whenever she rang the bell.',
                    'IV.5': 'A schoolgirl reads the printed label, Bell,',
                    'VI.6': 'She taps it once. I turn towards the bell.'}.items():
        call('resolve', session, k, '--editor', 'Kit Vale', '--text', text)
    call('show', session, 'I.1')
    call('status', session)
    call('publish', session, out/'edition')
    call('publish', out/'edition/session.json', out/'reopened')
    for name in ('baseline.json', 'session.json', 'report.json', 'reading.html', 'manuscript.txt'):
        assert (out/'edition'/name).read_bytes() == (out/'reopened'/name).read_bytes(), name
    print('重开归档；五个输出均逐字节相同。')
