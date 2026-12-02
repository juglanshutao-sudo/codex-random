"""Replay actual archived evidence, then introduce three concrete certificate errors."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, expected=0):
    p = subprocess.run([sys.executable, '-B', str(ROOT/'hemisphere.py'), *args],
                       text=True, capture_output=True)
    print('$ hemisphere.py',*(Path(a).name if Path(a).is_absolute() else a for a in args))
    print((p.stdout+p.stderr).strip())
    print('exit',p.returncode)
    assert p.returncode==expected


def main():
    model = ROOT/'examples/szilassi.obj'
    archived = ROOT/'evidence/szilassi-report.json'
    cli(model,'--verify',archived)
    with tempfile.TemporaryDirectory() as work:
        proof = Path(work)/'proof.json'
        bad = Path(work)/'changed.json'
        report = json.loads(archived.read_text())
        print('[edit] claim only face 2 reverses')
        report['components'][0]['flip_faces'] = [2]
        bad.write_text(json.dumps(report))
        cli(model,'--verify',bad,expected=1)
        mesh = ROOT/'examples/mobius.json'
        cli(mesh,'--json','-o',proof)
        cli(mesh,'--verify',proof)
        report = json.loads(proof.read_text())
        print('[edit] invert the parity claim on the first edge of the conflict circuit')
        report['components'][0]['conflict_cycle'][0]['xor'] ^= 1
        bad.write_text(json.dumps(report))
        cli(mesh,'--verify',bad,expected=1)
        report = json.loads(proof.read_text())
        print('[edit] remove the boundary circuit')
        report['components'][0]['boundary_loops'] = []
        bad.write_text(json.dumps(report))
        cli(mesh,'--verify',bad,expected=1)


if __name__=='__main__':
    main()
