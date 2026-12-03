"""Read a package as a typesetter would and independently check its local image links and bytes."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess


def images(value):
    if isinstance(value, dict):
        if value.get('t') == 'Image':
            yield value['c'][2][0]
            return
        for child in value.values():
            yield from images(child)
    elif isinstance(value, list):
        for child in value:
            yield from images(child)


def verify(package, notebook=None):
    manifest = json.loads((package/'manifest.json').read_bytes())
    if notebook and sha256(notebook.read_bytes()).hexdigest() != manifest['source_sha256']:
        raise ValueError('input notebook SHA-256 mismatch')
    # Trust file hashes from the source report only after rereading all referenced bytes.
    recorded = []
    for row in manifest['references']:
        if row['status'] != 'exported':
            continue
        path = Path(row['path'])
        if path.parent != Path('images') or path.stem != row['sha256']:
            raise ValueError(f'noncanonical manifest path: {path}')
        data = (package/path).read_bytes()
        if sha256(data).hexdigest() != row['sha256'] or len(data) != row['bytes']:
            raise ValueError(f'image mismatch: {path}')
        recorded.append(path.as_posix())
    ast = json.loads(subprocess.check_output(
        ['pandoc','--from','commonmark+pipe_tables+strikeout+task_lists+tex_math_dollars','-t','json'],
        input=(package/'book.md').read_bytes()))
    on_disk = {p.relative_to(package).as_posix() for p in (package/'images').iterdir()}
    parsed = [url for url in images(ast) if url in on_disk or url in recorded]
    if Counter(parsed) != Counter(recorded) or on_disk != set(recorded):
        raise ValueError('Markdown links, manifest references and copies on disk disagree')
    print(f'verified {len(recorded)} exported references and {len(on_disk)} image files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('package', type=Path)
    p.add_argument('notebook', type=Path, nargs='?')
    args = p.parse_args()
    try:
        verify(args.package, args.notebook)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        p.exit(1, f'verification failed: {exc}\n')
