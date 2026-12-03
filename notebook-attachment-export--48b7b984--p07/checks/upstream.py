"""Run the independent HTML oracle and preprocessor baseline against a pinned notebook."""
import argparse
import base64
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
from urllib.request import urlopen

import nbconvert
import nbformat
from nbconvert.preprocessors import ExtractAttachmentsPreprocessor

URL = ('https://raw.githubusercontent.com/jupyter/nbconvert/'
       '3793bf8574408dc6c38266b8c9a80be015285386/tests/exporters/files/attachment.ipynb')
DIGEST = '51ae8d8de92a030cda35422316dd7882dde395f7a329867b43fcc9dcf731568d'


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []

    def handle_starttag(self, tag, attrs):
        src = dict(attrs).get('src', '')
        if tag == 'img' and src.startswith('data:'):
            header, data = src.split(',', 1)
            binary = base64.b64decode(data)
            self.items.append(dict(mime=header[5:].split(';')[0], bytes=len(binary),
                                   sha256=sha256(binary).hexdigest()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('fixture', type=Path)
    p.add_argument('--fetch', action='store_true', help='download into a new file')
    p.add_argument('--compare', type=Path, help='check a P07 output directory against HTML')
    args = p.parse_args()
    if args.fetch:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
        assert sha256(data).hexdigest() == DIGEST
        with args.fixture.open('xb') as output:
            output.write(data)
    source = args.fixture.read_bytes()
    assert sha256(source).hexdigest() == DIGEST
    nb = nbformat.reads(source.decode(), as_version=4)
    nbformat.validate(nb)
    html, _ = nbconvert.HTMLExporter().from_notebook_node(nb)
    images = Images()
    images.feed(html)
    assert len(images.items) == len(nb.cells) == 2
    for cell, row in zip(nb.cells, images.items, strict=True):
        decoded = base64.b64decode(cell.attachments['image.png'][row['mime']])
        assert sha256(decoded).hexdigest() == row['sha256']
    _, res = ExtractAttachmentsPreprocessor().preprocess(nb, {'output_files_dir':'assets','outputs':{}})
    baseline = {key:sha256(data).hexdigest() for key,data in res['outputs'].items()}
    report = dict(source_sha256=DIGEST, nbconvert=nbconvert.__version__, nbformat=nbformat.__version__,
                  html_embedded=images.items, extract_attachments_output=baseline)
    ast = json.loads(subprocess.check_output(['pandoc','-f','commonmark','-t','json'],
                     input=b'![real][a] and `![fake](attachment:no)`\n\n[a]: attachment:ok\n'))
    nodes = ast['blocks'][0]['c']
    assert [n['t'] for n in nodes] == ['Image','Space','Str','Space','Code']
    report['pandoc_probe'] = [[n['t'],n['c'][-1]] for n in nodes if n['t'] in ('Image','Code')]
    if args.compare:
        manifest = json.loads((args.compare/'manifest.json').read_bytes())
        actual = []
        for row in manifest['references']:
            binary = (args.compare/row['path']).read_bytes()
            digest = sha256(binary).hexdigest()
            assert digest == row['sha256']
            actual.append(dict(mime=row['mime'], bytes=len(binary), sha256=digest))
        assert actual == images.items
        report['export_matches_html'] = True
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
