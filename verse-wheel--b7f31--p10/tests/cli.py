import json
from pathlib import Path
import subprocess
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
spec = dict(v='1', seed='北 岸+&', motif='letter', act='cross')

def run(*args):
    return subprocess.run(['node', str(ROOT / 'cli.cjs'), *args], capture_output=True, text=True)

a = run('--bookmark', urlencode(spec), '--format', 'json')
b = run('--seed', spec['seed'], '--motif', 'letter', '--act', 'cross', '--format', 'json')
assert a.returncode == b.returncode == 0 and a.stdout == b.stdout
obj = json.loads(a.stdout)
assert obj['spec'] == spec and len(obj['passages']) == 6
assert run('--act', 'bad').returncode == 2 and run('--format', 'bad').returncode == 2
assert run('--help').returncode == 0
print('CLI bookmark and direct input reproduced identical JSON; invalid flags exited 2.')
