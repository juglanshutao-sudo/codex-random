"""Independent UI and file round trip. No workbench scripts or allocation API are read."""
import argparse
from collections import Counter
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
from threading import Thread

from openpyxl import load_workbook
from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
CASE = json.loads((HERE / 'field-input.json').read_text())
VIEWPORTS = {'desktop': (1366, 900), 'narrow': (390, 844)}
COLS, ROWS = CASE['grid']
CODES = 'ABCDEFGHIJ'
EXPECTED = CASE['rows']


@contextmanager
def local_file_server():
    files = {}

    class FileHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in files:
                self.send_error(404)
                return
            file, mime = files[self.path]
            payload = file.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(('127.0.0.1', 0), FileHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}', files
        finally:
            server.shutdown()
            thread.join()


def quantity_table(page):
    return dict(zip(CODES, [int(s) for s in page.locator('tbody tr td:nth-child(2)').all_text_contents()], strict=True))


def rows_from_drawing(svg):
    # Locate marks as a viewer would, by their visible positions. Sheet margins/legends may vary.
    tokens = svg.locator('text').evaluate_all("""els => els.map(e => {
      const b = e.getBoundingClientRect();
      return [e.textContent.trim(), b.x+b.width/2, b.y+b.height/2];
    })""")
    # Different fonts/glyph widths can shift apparent centers; baseline positions are more stable.
    positions = svg.locator('text').evaluate_all("""els => els.filter(e => {
      return /^[A-J×]$/.test(e.textContent.trim()) && e.getNumberOfChars() === 1;
    }).map(e => {
      const p = e.getStartPositionOfChar(0).matrixTransform(e.getScreenCTM());
      return [e.textContent.trim(),p.x,p.y];
    })""")
    lines = {}
    for code, x, y in positions:
        lines.setdefault(round(y, 1), []).append((x, code))
    lines = [sorted(line) for _, line in sorted(lines.items()) if len(line) == COLS]
    assert len(lines) == ROWS, f'Expected {ROWS} printed rows of {COLS} symbols'
    return [''.join(code for _, code in line) for line in lines], [v for v, _, _ in tokens if v not in list(CODES+'×')]


def check_grid(rows, variant):
    stock = CASE['stocks'][variant]
    deficit_code = 'J' if variant == 'first' else 'B'
    observed = Counter(''.join(rows))
    assert all(observed[c] == stock[c] for c in CODES)
    assert observed['×'] == 3 and sum(observed.values()) == 288
    for row_in, row_out in zip(EXPECTED, rows, strict=True):
        for source, actual in zip(row_in, row_out, strict=True):
            assert actual in ('D', '×') if source == deficit_code else actual == source
    return dict(observed)


def pointer_readings(page, svg, rows, variant, touch):
    deficit_code = 'J' if variant == 'first' else 'B'
    targets = [(1, 1), (1, 24), (12, 1), (12, 24), (3, 9), (7, 7), (6, 17)]
    targets += [(r, c) for r, row in enumerate(EXPECTED, 1)
                for c, code in enumerate(row, 1) if code == deficit_code]
    result = []
    for r, c in dict.fromkeys(targets):
        svg.scroll_into_view_if_needed()
        x, y = svg.evaluate("""(s, a) => {
          const [row,col,w,h] = a, b = s.viewBox.baseVal;
          const p = new DOMPoint(b.x+(col-.5)*b.width/w,b.y+(row-.5)*b.height/h)
                    .matrixTransform(s.getScreenCTM());
          return [p.x,p.y];
        }""", [r, c, COLS, ROWS])
        if touch:
            page.touchscreen.tap(x, y)
        else:
            page.mouse.click(x, y)
        note = page.locator('#view-note')
        expect(note).to_contain_text(f'第 {r} 行 · 第 {c} 列')
        message = note.inner_text()
        src, actual = EXPECTED[r-1][c-1], rows[r-1][c-1]
        body = message.split('列', 1)[1]
        assert re.findall('[A-J]', body) == ([src] if actual in [src, '×'] else [src, actual]), message
        if actual == '×':
            assert '缺砖' in body, message
        result.append([r, c, src, actual, message])
    return result


def read_with_calc(csv_file, out):
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        cwd = tmp / 'calc-profile'
        result = subprocess.run(['soffice', '--headless', '-env:UserInstallation='+cwd.as_uri(),
             '--infilter=Text - txt - csv (StarCalc):44,34,76,1', '--convert-to', 'xlsx',
             '--outdir', str(tmp), str(csv_file)], capture_output=True, text=True, timeout=90, check=True)
        book_file = tmp / (csv_file.stem+'.xlsx')
        assert book_file.is_file(), result.stderr
        book = load_workbook(book_file, read_only=True, data_only=True)
        values = list(book.active.values)
        book.close()
    return values


def check_sheet(sheet, variant, counts):
    header = next(row for row in sheet if '实际用量' in row and '代码' in row)
    i_code, i_used, i_cap, i_free = [header.index(k) for k in ('代码','实际用量','库存上限','余量')]
    records = [r for r in sheet if r[i_code] in list(CODES+'×')]
    assert len(records) == len({r[i_code] for r in records}) == 11
    stock = CASE['stocks'][variant]
    for row in records:
        code, used = row[i_code], row[i_used]
        assert used == counts.get(code, 0)
        if code in stock:
            assert (row[i_cap], row[i_free]) == (stock[code], stock[code]-used)
    return {r[i_code]:r[i_used] for r in records}


def pairing_receipt(svg_name, csv_name, root_title, sheet):
    header, *records = sheet
    assert '单号' in str(header[-1]), f'No plan number in final Calc column {header[-1]!r}'
    ids = [row[-1] for row in records]
    assert len(ids) == len(CODES) + 1
    assert all(isinstance(value, str) and value.strip() == value and value for value in ids)
    assert len(set(ids)) == 1, 'Ledger contains multiple plan numbers'
    plan = ids[0]
    matches = {'SVG root title':plan in root_title, 'SVG filename':plan in svg_name,
               'CSV filename':plan in csv_name}
    assert all(matches.values()), (plan,matches)
    return {'id':plan,'root_title':root_title,'csv_last_header':header[-1],
            'csv_rows_checked':len(ids),'same_pair_accepted':True}


def compare_pair(chart, ledger):
    csv_plan = ledger['receipt']['id']
    return csv_plan in chart['receipt']['root_title'] and csv_plan in chart['svg_file']


def download(page, name, output):
    with page.expect_download() as event:
        page.get_by_role('button', name=name).click()
    file = output / event.value.suggested_filename
    event.value.save_as(file)
    return file


def run_viewport(browser, label, out, app_url, export_url, external_files, require_plan_id):
    w,h = VIEWPORTS[label]
    touch = label == 'narrow'
    options = dict(viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch,
                   device_scale_factor=2 if touch else 1)
    context = browser.new_context(**options,accept_downloads=True)
    page = context.new_page()
    page.goto(app_url)
    with page.expect_file_chooser() as chosen:
        page.get_by_role('button',name='导入自己的图片').click()
    chosen.value.set_files(HERE / CASE['source'])
    expect(page.get_by_text('channel-sail',exact=True)).to_be_visible()
    page.get_by_role('combobox').select_option(str(COLS))
    expect(page.get_by_role('combobox')).to_have_value(str(COLS))
    page.get_by_role('button',name='编号图',exact=True).click()
    svg = page.locator('svg[aria-label="编号施工图"]')
    assert rows_from_drawing(svg)[0] == EXPECTED
    assert quantity_table(page) == {c: CASE['unlimited_counts'].get(c,0) for c in CODES}
    result = {'viewport':[w,h], 'input':'touchscreen.tap' if touch else 'mouse.click',
              'devicePixelRatio':page.evaluate('devicePixelRatio'),
              'viewportCssWidth':page.evaluate('innerWidth'), 'variants':{}}
    for variant, stock in CASE['stocks'].items():
        folder = out / label / variant
        folder.mkdir(parents=True,exist_ok=True)
        for code,limit in stock.items():
            field = page.get_by_role('spinbutton', name=re.compile('^'+code+' '))
            field.fill(str(limit))
            field.press('Tab')
        expect(page.locator('#stats-changed')).to_have_text('1')
        expect(page.locator('#stats-missing')).to_have_text('3')
        expect(page.locator('#stats-total')).to_have_text('288')
        assert quantity_table(page) == stock
        rows = rows_from_drawing(svg)[0]
        counts = check_grid(rows,variant)
        readings = pointer_readings(page,svg,rows,variant,touch)
        if variant == 'first':
            page.screenshot(path=folder/'workbench.png',scale='css')
        svg_file = download(page,'下载编号图 SVG',folder)
        csv_file = download(page,'导出用料 CSV',folder)

        external_files['/chart.svg'] = svg_file,'image/svg+xml'
        viewer = browser.new_context(**options)
        external = viewer.new_page()
        external.goto(export_url+'/chart.svg')
        independent_svg = external.locator(':root')
        assert independent_svg.evaluate("e=>[e.tagName,document.contentType]") == ['svg','image/svg+xml']
        printed, extra_labels = rows_from_drawing(independent_svg)
        assert printed == rows
        if variant == 'first':
            external.screenshot(path=folder/'standalone.png',scale='css')
        svg_titles = independent_svg.locator('title,desc').all_text_contents()
        root_title = independent_svg.evaluate("e=>Array.from(e.children).find(child=>child.localName==='title')?.textContent || ''")
        viewer.close()
        sheet = read_with_calc(csv_file,folder)
        ledger = check_sheet(sheet,variant,counts)
        result['variants'][variant] = {'svg_file':svg_file.name,'csv_file':csv_file.name,
               'counts':ledger, 'rows':printed,'taps':readings,
               'svg_titles':svg_titles, 'extra_printed_text':extra_labels, 'calc_cells':sheet}
        if require_plan_id:
            result['variants'][variant]['receipt'] = pairing_receipt(
                svg_file.name,csv_file.name,root_title,sheet)
    context.close()
    a,b = result['variants'].values()
    wrong = [k for k in CODES+'×' if a['counts'][k] != b['counts'][k]]
    assert wrong == ['B','J']
    result['mixed_pair'] = {'same_svg_name':a['svg_file']==b['svg_file'],
        'same_csv_name':a['csv_file']==b['csv_file'], 'equal_total':sum(a['counts'].values())==sum(b['counts'].values()),
        'equal_missing':a['counts']['×']==b['counts']['×'],
        'mismatch_when_matching_first_svg_with_second_csv':wrong}
    if require_plan_id:
        assert compare_pair(a,a) and compare_pair(b,b)
        first_with_second = compare_pair(a,b)
        second_with_first = compare_pair(b,a)
        assert not first_with_second and not second_with_first
        result['mixed_pair']['first_svg_second_csv'] = 'rejected: different plan numbers'
        result['mixed_pair']['second_svg_first_csv'] = 'rejected: different plan numbers'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--require-plan-id',action='store_true',help='Check standalone root title, both filenames and all Calc ledger IDs, and reject mixed pairs.')
    args = parser.parse_args()
    target = args.app.resolve(strict=True)
    output = args.out.resolve()
    output.mkdir(parents=True,exist_ok=True)
    os.environ.setdefault('XDG_CONFIG_HOME','/tmp')
    os.environ.setdefault('XDG_CACHE_HOME','/tmp')
    report = {'require_plan_id':args.require_plan_id,'test':'FDEEP-TESSERA-P01-R1', 'case':CASE['source'],
              'versions':{'Python':platform.python_version(),'Playwright':version('playwright'),
                          'Calc':subprocess.check_output(['soffice','--version'],text=True).strip(),
                          'openpyxl':version('openpyxl')}, 'sessions':{}}
    with local_file_server() as (app_url, app_files), local_file_server() as (url, files), sync_playwright() as p:
        app_files['/'] = target,'text/html; charset=utf-8'
        browser = p.chromium.launch(executable_path=shutil.which('chromium'))
        report['versions']['Chromium'] = browser.version
        for label in VIEWPORTS:
            report['sessions'][label] = run_viewport(browser,label,output,app_url,url,files,args.require_plan_id)
            (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
            print(label,'passed',report['sessions'][label]['mixed_pair'],flush=True)
        browser.close()


if __name__ == '__main__':
    main()
