"""Generate a training copy with a stale bibliography link, or apply its repair."""
import argparse
from pathlib import Path
from zipfile import ZipFile


def edit(source, destination, *, repair=False):
    original = b's04.xhtml#pgepubid00495'
    changed = b's04.xhtml#old-bibliography'
    before, after = (changed, original) if repair else (original, changed)
    with ZipFile(source) as src:
        nav = src.read('EPUB/nav.xhtml')
        if nav.count(before) != 1:
            raise ValueError("expected exactly one bibliography href in the training book")
        with ZipFile(destination, 'x') as dst:
            for entry in src.infolist():
                data = nav.replace(before, after) if entry.filename == 'EPUB/nav.xhtml' else src.read(entry)
                dst.writestr(entry, data)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('destination', type=Path)
    p.add_argument('--repair', action='store_true')
    args = p.parse_args()
    edit(args.source, args.destination, repair=args.repair)
