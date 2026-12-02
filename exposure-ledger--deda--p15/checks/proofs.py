"""Check proof cell labels, pagination, source thumbnails and frame references."""
from html.parser import HTMLParser
import csv
import json
import shutil
import tempfile
from pathlib import Path
from PIL import Image
from replay import ROOT, run


class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pages = []
        self.row = None
        self.cell = None
        self.images = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'section':
            self.pages.append({})
        elif tag == 'tr' and 'data-frame' in a:
            self.row = []
            self.pages[-1][int(a['data-frame'])] = self.row
        elif tag == 'td':
            self.cell = []
            self.row.append((a.get('class'), self.cell))
        elif tag == 'img':
            self.images.append(a['src'])

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == 'td':
            self.cell = None
        elif tag == 'tr':
            self.row = None


def proof_check(temp):
    shot, out = temp/'源', temp/'校样'
    shutil.copytree(ROOT/'demo', shot)
    config = json.loads((shot/'shot.json').read_text())
    config['layers'].append('extra')
    (shot/'shot.json').write_text(json.dumps(config))
    with (shot/'sheet.csv').open(encoding='utf8',newline='') as f:
        rows = list(csv.reader(f))
    for i, row in enumerate(rows):
        row.insert(-1, 'extra' if i == 0 else ('-' if i == 1 else '.'))
    rows[2][1] = 'harbor'  # explicitly expose an identical drawing
    rows[2][-1] = 'note <script> & "retake"'
    with (shot/'sheet.csv').open('w',newline='',encoding='utf8') as f:
        csv.writer(f).writerows(rows)
    run('render',shot,out)
    read = Reader()
    html = (out/'proof.html').read_text()
    read.feed(html)
    assert len(read.pages) == 8
    assert [list(p) for p in read.pages] == [list(range(i,i+8)) for i in (1,1,9,9,17,17,25,25)]
    p = read.pages[0]
    assert p[1][0] == (None,['001','00:00+00'])
    assert p[1][3] == ('clear',['透明','清空 −'])
    assert p[2][3] == ('hold',['透明','保持 ·'])
    assert p[2][2] == ('expose',['harbor','换画'])
    assert p[3][2] == ('hold',['harbor','保持 ·'])
    assert p[2][-1][1] == [rows[2][-1]]
    assert '<script>' not in html
    assert read.pages[-1][32][0] == (None,['032','00:02+07'])
    assert set(path for path in read.images if path.startswith('frames/')) == {
        f'frames/{i:05}.png' for i in range(1,33)}
    assert all((out/src).is_file() for src in read.images)
    with Image.open(out/'proof-cels/2.png') as art:
        assert art.getchannel('A').getextrema() == (0,255)
    print('5-layer 32-frame shot -> 8 pages (8 frames x 4 layer columns maximum)')
    print('explicit repeated cel = expose; inherited cel = hold; clear and held transparency retain distinct actions')
    print('frame 32 starts 00:02+07 at 12 fps; all 32 composite references resolve; cropped artwork retains original alpha')
    print('quoted markup note renders as literal text; all referenced proof images found')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        proof_check(Path(d))
