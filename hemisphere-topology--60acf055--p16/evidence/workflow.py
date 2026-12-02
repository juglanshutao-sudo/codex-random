"""Reproduce four CLI sessions in fresh scratch space, including recovery and I/O."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exercise(work):
    def cli(*args, expected=0):
        print('$ python -B hemisphere.py',*args)
        result = subprocess.run([sys.executable,'-B',str(ROOT/'hemisphere.py'),*args],
                                text=True,capture_output=True,cwd=work)
        print((result.stdout + result.stderr).strip())
        print('exit',result.returncode)
        assert result.returncode == expected
    for name in ['szilassi.obj','mobius.json','pinched.obj']:
        shutil.copyfile(ROOT/'examples'/name,work/name)
    model = work/'szilassi.obj'
    initial = digest(model)
    cli('szilassi.obj','--require','closed-orientable')
    lines = model.read_text().splitlines()
    deleted = next(i for i,s in enumerate(lines) if s.startswith('f '))
    print(f'[edit copy] remove OBJ face at line {deleted+1} from open.obj')
    (work/'open.obj').write_text('\n'.join(lines[:deleted]+lines[deleted+1:]) + '\n')
    cli('open.obj','--require','closed-orientable',expected=1)
    print(f'[edit copy] reverse the same face in rewound.obj')
    words = lines[deleted].split()
    lines[deleted] = ' '.join(['f'] + list(reversed(words[1:])))
    (work/'rewound.obj').write_text('\n'.join(lines)+'\n')
    cli('rewound.obj')
    cli('mobius.json','--require','orientable',expected=1)
    cli('pinched.obj','--require','manifold',expected=1)
    cli('pinched.obj','--json','-o','inspection.json')
    report = json.loads((work/'inspection.json').read_text())
    print('[reopen JSON] pinched fan face IDs and OBJ lines',
          [[(f,report['face_lines'][f]) for f in fan]
           for fan in report['components'][0]['bad_vertices'][0]['fans']])
    cli('szilassi.obj','-o','szilassi.obj',expected=2)
    assert digest(model) == initial
    print('[input hash before/after]', initial)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as scratch:
        exercise(Path(scratch))
