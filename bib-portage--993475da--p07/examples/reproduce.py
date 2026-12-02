"""Rebuild the manuscript in two isolated directories and compare the bibliographies."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent

def execute(args, cwd):
    print('$', ' '.join(str(arg) for arg in args))
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stdout[-5000:] + result.stderr)
    if args[0] == 'bibtex' or args[0] == sys.executable:
        print(result.stdout.rstrip())
    return result

def tex(directory):
    execute(['pdflatex', '-no-shell-escape', '-interaction=nonstopmode', '-halt-on-error', 'paper.tex'], directory)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', type=Path, help='new directory for inspected artifacts')
    destination = parser.parse_args().save
    if destination and destination.exists():
        parser.error('choose a new --save directory')
    with TemporaryDirectory() as temp:
        root = Path(temp)
        full = root/'full'
        subset = root/'subset'
        shutil.copytree(HERE/'manuscript', full)
        # The submission directory contains the manuscript and exported database.
        shutil.copytree(full, subset, ignore=shutil.ignore_patterns('*.bib'))
        tex(full)
        first_aux = (full/'paper.aux').read_bytes()
        execute([sys.executable, '-B', HERE.parent/'bibportage.py', 'paper.aux', '-o', 'transfer'], full)
        shutil.copy(full/'transfer/references.bib', subset)
        paper = subset/'paper.tex'
        paper.write_text(paper.read_text().replace('{abbreviations,library}', '{references}'))
        for directory in (full, subset):
            if directory == subset:
                tex(directory)
            execute(['bibtex','paper'], directory)
            tex(directory)
            tex(directory)
            log = (directory/'paper.log').read_text()
            if 'undefined citations' in log or 'undefined references' in log:
                raise ValueError('unresolved references')
        bbl = (full/'paper.bbl').read_bytes()
        if bbl != (subset/'paper.bbl').read_bytes():
            raise ValueError('rendered bibliographies differ')
        full_text = execute(['pdftotext','-layout','paper.pdf','-'], full).stdout
        sub_text = execute(['pdftotext','-layout','paper.pdf','-'], subset).stdout
        if full_text != sub_text or '[?]' in sub_text:
            raise ValueError('extracted manuscript text differs or includes unresolved labels')
        print('matching bibliography SHA-256:', sha256(bbl).hexdigest())
        print('matching extracted manuscript text SHA-256:', sha256(sub_text.encode()).hexdigest())
        if destination:
            destination.mkdir(parents=True)
            (destination/'extraction.aux').write_bytes(first_aux)
            shutil.copytree(full/'transfer', destination/'transfer')
            for key, folder in [('full',full), ('subset',subset)]:
                for suffix in ('blg','bbl','aux'):
                    shutil.copy(folder/f'paper.{suffix}', destination/f'{key}.{suffix}')
            shutil.copy(subset/'chapters/tides.aux', destination/'tides.aux')
            shutil.copy(subset/'paper.pdf', destination/'manuscript.pdf')
            (destination/'manuscript.txt').write_text(sub_text)

if __name__ == '__main__':
    main()
