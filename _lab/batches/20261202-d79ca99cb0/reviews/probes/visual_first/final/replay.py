"""Independent Chromium replay for the Rolling Quill and Last Words editions."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import xml.etree.ElementTree as ET
import zipfile

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent
PROJECTS = {
    "P15": "rolling-quill--d79ca99cb0--p15",
    "P16": "last-words--d79ca99cb0--p16",
}


def read_input(name):
    return json.loads((ROOT / "inputs" / name).read_text(encoding="utf-8"))


def validate_marks(path, view_box):
    x, y, width, height = map(float, view_box.split())
    segments = re.findall(r"M ([-.\d]+) ([-.\d]+) h ([.\d]+) M ([-.\d]+) ([-.\d]+) v ([.\d]+)", path)
    expected = {(round(cx, 6), round(cy, 6))
                for cx in (x + 1.45, x + width - 1.45)
                for cy in (y + 1.45, y + height - 1.45)}
    centers = set()
    for left, cy, horizontal, cx, top, vertical in segments:
        assert float(horizontal) == float(vertical) == 1.3
        assert abs(float(cx) - float(left) - 0.65) < 1e-6
        assert abs(float(cy) - float(top) - 0.65) < 1e-6
        centers.add((round(float(cx), 6), round(float(cy), 6)))
    assert centers == expected


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def quill(pg, w, save, out):
    L = pg.locator
    blue, red = ('#234789', '#ac3154')
    doc = read_input('thread-of-salt.json')
    L('#file').set_input_files({'name': 'thread.json', 'mimeType': 'application/json', 'buffer': json.dumps(doc).encode()})
    pg.wait_for_function("()=>document.getElementById('workName').textContent==='Thread of salt'")
    L('#next').click()
    assert L('#readings').is_visible()
    L('#art').click()
    assert not L('#readings').is_visible() and (not L('#play').is_visible())
    attrs = ['d', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'fill']

    def check_svg(xml):
        a = ET.fromstring(xml)
        svgpaths = a.findall('.//{*}path')
        actual = L('#stage path').evaluate_all('(nodes,attrs)=>nodes.map(n=>attrs.map(k=>n.getAttribute(k)))', attrs)
        assert L('#stage').get_attribute('viewBox') == a.get('viewBox') and actual == [[z.get(k) for k in attrs] for z in svgpaths]
        return a
    original = check_svg(save('#export', 'full.svg').read_bytes())
    assert all((z.get('stroke-width') == '0.35' for z in original.findall('.//{*}path')))
    L('#press summary').click()
    L('#pass').select_option(red)
    L('#earlier').click()
    L('#marks').check()
    sg = save('#export', 'first.svg').read_bytes()
    check_svg(sg)
    z = save('#pack', 'passes.zip')
    with zipfile.ZipFile(z) as pack:
        assert pack.testzip() is None
        manifest = json.loads(pack.read('manifest.json'))
        passes = manifest['passes']
        print(w, 'pass records', passes, 'page', manifest['viewBox'])
        assert [r['pens'] for r in passes] == [[2], [1, 3]] and [r['ink'] for r in passes] == [red, blue]
        assert pack.read(passes[0]['file']) == sg and set(pack.namelist()) == {'manifest.json', 'overprint.svg', *(r['file'] for r in passes)}
        shape = original.get('viewBox')
        full = ET.fromstring(pack.read('overprint.svg'))
        groups = lambda a: a.findall('{*}g')
        label = '{http://www.inkscape.org/namespaces/inkscape}label'
        print(w, 'overprint groups', [g.get(label) for g in groups(full)])
        assert [g.get(label) for g in groups(full) if g.get(label).startswith('Pen')] == ['Pen 2', 'Pen 1', 'Pen 3']
        marks = []
        for index, r in enumerate(passes):
            a = ET.fromstring(pack.read(r['file']))
            assert a.get('viewBox') == full.get('viewBox') == shape and a.get('width') == original.get('width')
            for g in groups(a):
                path = g.find('{*}path')
                assert path.get('stroke') == r['ink']
                if g.get(label) == 'Registration':
                    marks.append(path.get('d'))
        assert len(marks) == 2 and marks[0] == marks[1] and (marks[0].count('M ') == 8)
        validate_marks(marks[0], shape)
    j = save('#save', 'draft.json')
    jd = json.loads(j.read_text())
    assert jd['inkOrder'] == [red, blue] and jd['registrationMarks']
    L('#file').set_input_files(j)
    L('#art').click()
    print('marks reopened', L('#marks').is_checked())
    assert L('#marks').is_checked()


def poem(pg, w, save, out):
    L = pg.locator
    L('#new').click()
    L('#namefield').fill('Moon echo')
    L('#mode').select_option('marks')
    L('#inputsource').fill('潮|echo\n桥|echo')
    L('#creditfield').fill('River study')
    L('#apply').click()
    bodies = ['雨落成', 'First rail', '日照旧', 'Night train']
    for i, v in enumerate(bodies):
        L('.body').nth(i).fill(v)
    L('.end').nth(3).click()
    L('#tail').fill('!')
    L('#stanza').check()
    L('.end').nth(1).click()
    L('#tail').fill('?')
    original = save('#save', 'original.json')
    assert json.loads(original.read_text()) == read_input('moon-echo.json')
    L('#source').click()
    L('#inputsource').fill('灯|潮\n\necho|桥|echo')
    print(w, 'default preview', L('#formhint').inner_text())
    assert L('#retain').input_value() == 'anchors'
    L('#apply').click()
    assert [x.input_value() for x in L('.body').all()] == ['', *bodies]
    assert [x.inner_text() for x in L('.end').all()] == ['灯', '潮', 'echo?', '桥', 'echo!']
    L('#source').click()
    L('#retain').select_option('manual')
    L('#arrange').click()
    L('#destination').select_option('2')
    L('#origin').select_option('4')
    print('preview', L('#previewline').inner_text(), L('#placement-status').inner_text())
    L('#keep-placement').click()
    L('#apply').click()
    assert [x.input_value() for x in L('.body').all()] == ['', '雨落成', 'Night train', '日照旧', 'First rail']
    assert [x.inner_text() for x in L('.end').all()] == ['灯', '潮', 'echo!', '桥', 'echo?']
    assert 'stanza' in L('.line').nth(2).get_attribute('class')
    L('.body').first.fill('山上有')
    j = save('#save', 'revised.json')
    L('#file').set_input_files(j)
    pg.wait_for_function("()=>document.querySelector('#notice').textContent.includes('Opened')")
    L('#read').click()
    assert L('#extracted').inner_text() == '灯潮\n\necho桥echo'
    txt = save('#export', 'both.txt').read_text()
    assert '雨落成潮\n\nNight train echo!' in txt and 'First rail echo?' in txt
    pg.evaluate('window.print=()=>window.printRequested=true')
    L('#print').click()
    assert pg.evaluate('window.printRequested')
    pdf = out / (str(w) + '-edition.pdf')
    pg.pdf(path=str(pdf), format='A4', print_background=True)
    result = subprocess.check_output(['pdftotext', '-layout', str(pdf), '-'], text=True)
    assert all((z in result for z in ['Moon echo', 'Night train echo!', 'First rail echo?', 'River study', 'echo桥echo'])) and 'Writing desk' not in result
    print(w, 'pdf', repr(result))
    pg.reload()
    assert L('.body').nth(2).input_value() == 'Night train' and 'stanza' in L('.line').nth(2).get_attribute('class')
    L('#source').click()
    L('#inputsource').fill('灯|潮|echo|echo')
    print('removal preview', L('#formhint').inner_text())
    L('#apply').click()
    assert L('.body').count() == 4 and [e.input_value() for e in L('.body').all()] == ['山上有', '雨落成', 'Night train', 'First rail']
    L('#undo').click()
    assert L('.body').nth(3).input_value() == '日照旧'
    L('#source').click()
    L('#retain').select_option('lines')
    L('#inputsource').fill('水|灯|潮|echo|桥|echo')
    L('#apply').click()
    assert L('.body').first.input_value() == '山上有' and L('.end').first.inner_text() == '水'
    L('#undo').click()
    print('middle delete, positional mode, full draft restore OK')


def run(repo, out):
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise SystemExit("The output path must be new or an empty directory.")
    for folder in PROJECTS.values():
        if not (repo / folder / "index.html").is_file():
            raise SystemExit(f"Project not found under repository root: {folder}")
    if not shutil.which("pdftotext"):
        raise SystemExit("Install pdftotext from Poppler and add it to PATH.")
    out.mkdir(parents=True, exist_ok=True)
    executable = os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable)
        for slot, folder in PROJECTS.items():
            dest = out / slot
            dest.mkdir()
            handler = partial(QuietServer, directory=str(repo / folder))
            with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    for width in [1440, 390]:
                        page = browser.new_page(viewport={"width": width, "height": 844})
                        page.goto(f"http://127.0.0.1:{server.server_port}/")
                        def save(selector, filename):
                            with page.expect_download() as pending:
                                page.locator(selector).click()
                            path = dest / f"{width}-{filename}"
                            pending.value.save_as(path)
                            return path
                        (quill if slot == "P15" else poem)(page, width, save, dest)
                        assert page.evaluate("document.documentElement.scrollWidth") == width
                        page.close()
                        print(f"{slot} {width}px passed", flush=True)
                finally:
                    server.shutdown()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="Checked-out batch repository root")
    parser.add_argument("output", type=Path, help="New or empty output directory")
    args = parser.parse_args()
    run(args.repo.resolve(), args.output.resolve())
