"""Move a V1 bundle, edit the source archive, recover the database and run BibTeX."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run(root, *args, expected=0):
    process = subprocess.run([sys.executable, '-B', ROOT/'bibportage.py', *args], cwd=root,
                             text=True, capture_output=True)
    if process.returncode != expected:
        raise RuntimeError(process.stdout + process.stderr)
    return {'command': ['bibportage.py', *args], 'exit': process.returncode, 'result': json.loads(process.stdout)}


def main():
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root/'source archive'
        package = root/'received'
        shutil.copytree(ROOT/'examples/manuscript', source)
        shutil.copytree(ROOT/'evidence/demo/transfer', package)
        args = ('--source-root', 'source archive')
        history = [run(root, 'verify', 'received', *args)]
        bib = source/'library.bib'
        bib.write_bytes(b'Editor note added before the records.\n'+bib.read_bytes())
        history.append(run(root, 'verify', 'received', *args))
        assert len(history[-1]['result']['relocated']) == 4
        (package/'references.bib').unlink()
        history.append(run(root, 'verify', 'received', *args, expected=2))
        history.append(run(root, 'restore', 'received', 'reconstructed.bib', *args))
        (root/'paper.aux').write_text('\\citation{atlas,north,south}\n\\bibstyle{plain}\n\\bibdata{reconstructed}\n')
        compiled = subprocess.run(['bibtex','paper'], cwd=root, check=True, text=True, capture_output=True)
        bbl = (root/'paper.bbl').read_bytes()
        assert bbl == (ROOT/'evidence/demo/full.bbl').read_bytes()
        history.append({'command': ['bibtex', 'paper'], 'exit': compiled.returncode, 'stdout': compiled.stdout,
                        'bbl_sha256': sha256(bbl).hexdigest()})
        bib.write_bytes(bib.read_bytes().replace(b'Alma Shore', b'Rae Shore'))
        history.append(run(root, 'restore', 'received', 'failed.bib', *args, expected=2))
        assert not (root/'failed.bib').exists()
        print(json.dumps(history, indent=2))

if __name__ == '__main__':
    main()
