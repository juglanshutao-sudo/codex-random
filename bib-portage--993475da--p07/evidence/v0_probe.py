"""Probe the source-order assumption directly against classic BibTeX."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import subprocess

child = '@inproceedings{leaf,author={A. Person},title={Observed layers},crossref="volume"}'
parent = '@proceedings{volume,title=venue,booktitle=venue,year=2024,editor={Q. Editor}}'
unused = '@misc{unused,title="Outside the paper"}'
macro = '@string{venue="Quarterly Field Notes"}'

for label, records in [('full', [macro, unused, child, parent]),
                       ('closure', [macro, child, parent]),
                       ('direct_only', [child]), ('parent_first', [macro, parent, child])]:
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/'paper.aux').write_text('\\citation{leaf}\n\\bibstyle{plain}\n\\bibdata{library}\n')
        (root/'library.bib').write_text('\n'.join(records))
        proc = subprocess.run(['bibtex','paper'], cwd=tmp, capture_output=True, text=True)
        digest = hashlib.sha256((root/'paper.bbl').read_bytes()).hexdigest()
        print(label, proc.returncode, digest)
        print(proc.stdout.rstrip())
        if label == 'full':
            baseline = digest
        elif label == 'closure':
            assert digest == baseline and proc.returncode == 0
        else:
            assert digest != baseline and 'cross reference' in proc.stdout
