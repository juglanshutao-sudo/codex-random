"""Reconstruct published HTML image usage with the pinned nbconvert fixture's original bytes."""
import argparse
import base64
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import nbconvert
import nbformat

from upstream import DIGEST, Images

ROOT = Path(__file__).resolve().parents[1]


class Reopened(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            self.tags.append(dict(attrs))


def main(fixture):
    raw = fixture.read_bytes()
    assert sha256(raw).hexdigest() == DIGEST
    nb = nbformat.reads(raw.decode(), as_version=4)
    original, _ = nbconvert.HTMLExporter().from_notebook_node(nb)
    oracle = Images()
    oracle.feed(original)
    # Use the real upstream attachment bundles unmodified. Apply the published layout
    # patterns from Jupyter notebook issues 6191 and 1885 to each local image.
    sources = [
        '<div><center>\n<img src="attachment:image.png" alt="panel 1">\n</center></div>',
        '<div>\n<img src="attachment:image.png" align="right" width="500" alt="panel 2"/>\n</div>',
    ]
    for cell, text in zip(nb.cells, sources, strict=True):
        cell.source = text
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        notebook = folder/'reconstructed.ipynb'
        nbformat.write(nb, notebook)
        package = folder/'book'
        status = subprocess.run([sys.executable,ROOT/'export.py',notebook,package],
                                capture_output=True, text=True, check=True).stdout.strip()
        verification = subprocess.check_output([sys.executable, ROOT/'checks/check_package.py',
                                                package, notebook], text=True).strip()
        html = subprocess.check_output(['pandoc','-f','commonmark','-t','html5',package/'book.md'], text=True)
        reader = Reopened()
        reader.feed(html)
        assert len(reader.tags) == len(oracle.items) == 2
        measurements = []
        for index, (tag, ref) in enumerate(zip(reader.tags, oracle.items, strict=True), 1):
            data = (package/tag['src']).read_bytes()
            assert len(data) == ref['bytes'] and sha256(data).hexdigest() == ref['sha256']
            source_bundle = nb.cells[index-1].attachments['image.png']
            assert data == base64.b64decode(source_bundle[ref['mime']])
            assert tag['alt'] == f'panel {index}'
            measurements.append(dict(cell=index, html_attributes=tag, mime=ref['mime'],
                                     source_sha256=ref['sha256'], bytes=len(data)))
        assert reader.tags[1]['width'] == '500' and reader.tags[1]['align'] == 'right'
        print(json.dumps(dict(original_fixture_sha256=DIGEST, case='published HTML layout reconstructed '
                              'with both original cell-scoped bundles', export=status, verify=verification,
                              reopened_html=measurements), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path)
    main(parser.parse_args().fixture)
