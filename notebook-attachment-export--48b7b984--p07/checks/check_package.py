"""Reopen the book as HTML. Check image order, provenance, and delivered bytes per cell."""
import argparse
import base64
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess

DIALECT = 'commonmark+pipe_tables+strikeout+task_lists+tex_math_dollars'
GENERATED_PATH = re.compile(r'images/[0-9a-f]{64}\.(?:svg|png|jpg|gif|webp)')


class RenderedBook(HTMLParser):
    def __init__(self, manifest):
        super().__init__()
        suffix = (' @' + manifest['cell_marker_id']) if 'cell_marker_id' in manifest else ''
        self.markers = {f"notebook cell {c['number']} ({c['type']}){suffix}": c['number']
                        for c in manifest['cells']}
        self.order = []
        self.by_cell = {}
        self.current = None

    def handle_comment(self, value):
        if value.strip() in self.markers:
            self.current = self.markers[value.strip()]
            self.order.append(self.current)
            self.by_cell[self.current] = []

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            # In HTML the first occurrence of a duplicate attribute takes precedence.
            src = next((v for k, v in attrs if k == 'src'), None)
            if src and GENERATED_PATH.fullmatch(src):
                if self.current is None:
                    raise ValueError('local image appeared before the first cell')
                self.by_cell[self.current].append(src)


def source_bytes(notebook, row):
    cell = notebook['cells'][row['cell'] - 1]
    if row['origin'] == 'output':
        bundle = cell['outputs'][row['output'] - 1]['data']
    else:
        bundle = cell['attachments'][row['key']]
    payload = bundle[row['mime']]
    if isinstance(payload, list):
        payload = ''.join(payload)
    if row['mime'] == 'image/svg+xml' and payload.lstrip('\ufeff \t\r\n').startswith('<'):
        return payload.encode('utf-8')
    return base64.b64decode(re.sub(r'[ \t\r\n]', '', payload), validate=True)


def verify(package, notebook=None):
    manifest = json.loads((package/'manifest.json').read_bytes())
    source = None
    if notebook:
        raw = notebook.read_bytes()
        if sha256(raw).hexdigest() != manifest['source_sha256']:
            raise ValueError('input notebook SHA-256 mismatch')
        source = json.loads(raw)
    expected = {cell['number']: [] for cell in manifest['cells']}
    paths = set()
    for row in manifest['references']:
        if row['status'] != 'exported':
            continue
        path = row['path']
        if not GENERATED_PATH.fullmatch(path) or Path(path).stem != row['sha256']:
            raise ValueError(f'noncanonical manifest path: {path}')
        data = (package/path).read_bytes()
        if sha256(data).hexdigest() != row['sha256'] or len(data) != row['bytes']:
            raise ValueError(f'image mismatch: {path}')
        if source is not None and source_bytes(source, row) != data:
            raise ValueError(f"cell {row['cell']} source payload differs from {path}")
        expected[row['cell']].append(path)
        paths.add(path)
    html = subprocess.check_output(['pandoc','--from',DIALECT,'--to','html5','--wrap=none'],
                                   input=(package/'book.md').read_bytes())
    reader = RenderedBook(manifest)
    reader.feed(html.decode())
    reader.close()
    if reader.order != list(expected):
        raise ValueError(f'cell boundaries differ: expected {list(expected)}, read {reader.order}')
    for number, wanted in expected.items():
        seen = reader.by_cell[number]
        if seen != wanted:
            raise ValueError(f'cell {number} image order differs: expected {wanted}, read {seen}')
    on_disk = {p.relative_to(package).as_posix() for p in (package/'images').iterdir()}
    if on_disk != paths:
        raise ValueError('files in images/ differ from the manifest')
    print(f'verified {sum(map(len,expected.values()))} exported references and {len(paths)} image files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('package', type=Path)
    p.add_argument('notebook', type=Path, nargs='?')
    args = p.parse_args()
    try:
        verify(args.package, args.notebook)
    except (OSError, ValueError, TypeError, KeyError, IndexError, subprocess.CalledProcessError) as exc:
        p.exit(1, f'verification failed: {exc}\n')
