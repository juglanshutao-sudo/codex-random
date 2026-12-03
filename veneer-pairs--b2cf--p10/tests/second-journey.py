"""Replay V2 geometry and V3 coupon history with real browser events and a PDF export."""
import argparse
import json
import math
import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEY = 'veneer-pairs.b2cf.v1'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def upload(page, path):
    with page.expect_file_chooser() as chooser:
        page.get_by_role('button', name='打开', exact=True).click()
    chooser.value.set_files(path)
    page.wait_for_function("n => document.querySelector('#status').textContent.includes(n)", arg=path.name)


def stored(page):
    return page.evaluate('key => JSON.parse(localStorage.getItem(key))', KEY)


def edit(page, selector, value):
    field = page.locator(selector)
    field.fill(str(value))
    field.press('Tab')


def download(page, button, path):
    with page.expect_download() as item:
        page.locator(button).click()
    item.value.save_as(path)


def predict(angle):
    radians = math.radians(angle)
    return 0.26 / math.cos(radians) - 1.20 * math.tan(radians)


def fixture(path, gap):
    old = json.loads((ROOT / 'examples/feather-060.veneer.json').read_text())
    assert 'trials' not in old
    old['name'] = f'邻孔间距 {gap:.2f} mm'
    old['cal'].update(angle=0, kerf=0.40)
    def region(i, x):
        return dict(id=f'F0{i}', name=f'矩形 {i}', wood='maple', grain=0,
                    points=[[x,20], [x+12,20], [x+12,35], [x,35]])
    old['regions'] = [region(1,12), region(2,24 + gap)]
    path.write_text(json.dumps(old, ensure_ascii=False), encoding='utf-8')


def plate_markers(plate):
    # getScreenCTM includes the stage reflection, then remove its CSS/SVG scaling.
    return plate.locator('[data-risk]').evaluate_all('''markers => markers.map(el => {
        const svg = el.ownerSVGElement, b = el.getBBox();
        const center = new DOMPoint(b.x+b.width/2, b.y+b.height/2);
        const world = center.matrixTransform(el.getScreenCTM()).matrixTransform(svg.getScreenCTM().inverse());
        return [world.x, world.y];
    })''')


def print_packet(page, folder, stem):
    page.locator('#output').click()
    html = folder / f'{stem}.html'
    download(page, '#exportHtml', html)
    page.locator('dialog .close').click()
    paper = page.context.new_page()
    paper.set_content(html.read_text(), wait_until='load')
    return paper


def trials(page):
    return page.locator('#historyList [data-trial]')


def run(root_url, browser, out, tmp):
    errors = []
    desktop = browser.new_context(viewport={'width': 1360, 'height': 950}, accept_downloads=True)
    page = desktop.new_page()
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(root_url)
    page.locator('#lineview').click()
    assert page.locator('#lineview').get_attribute('aria-pressed') == 'true'
    page.locator('#preview').click()
    assert page.locator('#preview').get_attribute('aria-pressed') == 'true'
    risks = {}
    for gap, expected in [(0.20,'孔壁融合'), (0.40,'孔壁相接'), (2.00,None)]:
        file = tmp / f'gap-{gap:.2f}.json'
        fixture(file, gap)
        upload(page, file)
        if expected and not page.locator('#risks').evaluate('el => el.open'):
            page.locator('#riskTitle').click()
        text = page.locator('#riskList').inner_text()
        marks = plate_markers(page.locator('#stage'))
        risks[f'{gap:.2f}'] = {'text': text, 'markers': marks}
        if expected is None:
            assert not marks and page.locator('#audit').inner_text() == '通过'
            continue
        assert expected in text and 'F01' in text and 'F02' in text, text
        assert '底板上表面' in text and '底板下表面' in text, text
        assert len(marks) >= 1
        if gap == .20:
            page.screenshot(path=out/'desktop-risks.png', full_page=True)
            page.locator('#mirror').click()
            mirrored = plate_markers(page.locator('#stage'))
            assert len(mirrored) == len(marks)
            for front, back in zip(marks, mirrored):
                assert abs(136-front[0]-back[0]) < .02 and abs(back[1]-front[1]) < .02
            risks['0.20']['mirror'] = mirrored
            page.locator('#output').click()
            assert expected in page.locator('dialog').inner_text()
            page.locator('dialog .close').click()
            sheet = print_packet(page, tmp, 'risk-proof')
            for i in range(2):
                plate = sheet.locator('section').nth(i).locator('svg').first
                printed = plate_markers(plate)
                assert printed, f'no marker on sheet {i+1}'
                assert any(abs(q[0]-mirrored[0][0]) < .03 and abs(q[1]-mirrored[0][1]) < .03 for q in printed), (printed, mirrored)
            pdf = out/'risk-proof.pdf'
            sheet.pdf(path=pdf, prefer_css_page_size=True, print_background=True)
            sheet.close()
            with fitz.open(pdf) as doc:
                pdf_text = ''.join(p.get_text() for p in doc).replace(' ','')
                assert 'F01' in pdf_text and 'F02' in pdf_text and expected in pdf_text, pdf_text[:500]

    # Nonempty V1 observation: reopening through the file control must preserve it.
    old = json.loads((ROOT/'examples/feather-120.veneer.json').read_text())
    old['cal']['observation'] = .052
    legacy = tmp/'legacy-observed.veneer.json'
    legacy.write_text(json.dumps(old, ensure_ascii=False))
    upload(page, legacy)
    page.locator('#calTab').click()
    assert page.locator('#observation').input_value() and float(page.locator('#observation').input_value()) == .052
    assert stored(page)['cal']['observation'] == .052
    assert trials(page).count() == 1 and stored(page)['trials'][0]['observed'] == .052

    # Use the widened sample for a printable coupon packet, after exercising legacy migration.
    upload(page, ROOT/'examples/feather-spaced-120.veneer.json')
    page.locator('#materialsTab').click()
    page.locator('#parts').select_option('F07')
    page.locator('#calTab').click()
    assert page.locator('#calibration').is_visible() and not page.locator('#materials').is_visible()
    assert trials(page).count() == 0
    for i, (angle, reading) in enumerate([(12.5,.035), (12.0,.018)], start=1):
        edit(page, '#angle', angle)
        label = f'验收模拟-{i:02d}'
        page.locator('#trialLabel').fill(label)
        edit(page, '#observation', reading)
        assert trials(page).count() == i
        trial = stored(page)['trials'][-1]
        assert trial['label'] == label and trial['observed'] == reading, trial
        assert math.isclose(trial['predicted'], predict(angle), abs_tol=1e-8), trial
        assert 'observation' not in trial['conditions']
        assert (trial['conditions']['inlayT'], trial['conditions']['kerf'], trial['conditions']['plane'], trial['conditions']['angle']) == (1.2,.26,'normal',angle)
        assert trial['at']
    residuals = [.035-predict(12.5), .018-predict(12)]
    improvement = abs(residuals[0])-abs(residuals[1])
    trend = page.locator('#trend').inner_text()
    assert f'{improvement:.3f}' in trend, (trend, improvement)
    assert all(label in page.locator('#historyList').inner_text() for label in ['验收模拟-01','验收模拟-02'])
    trials(page).first.locator('summary').click()
    assert '0.018' in trials(page).first.inner_text()
    page.screenshot(path=out/'desktop-history.png', full_page=True)
    saved = out/'two-simulated-trials.veneer.json'
    download(page, '#save', saved)
    project = json.loads(saved.read_text())
    trial_ids = trials(page).evaluate_all("els => els.map(el=>el.getAttribute('data-trial'))")
    assert len(project['trials']) == 2 and len(set(trial_ids)) == 2
    page.reload()
    page.locator('#calTab').click()
    assert trials(page).count() == 2 and stored(page)['trials'] == project['trials']
    sheet = print_packet(page, tmp, 'coupon-history')
    pdf = out/'coupon-history.pdf'
    sheet.pdf(path=pdf, prefer_css_page_size=True, print_background=True)
    sheet.close()
    with fitz.open(pdf) as doc:
        pages = len(doc)
        all_text = ''.join(p.get_text() for p in doc).replace(' ','').replace('\n','')
        assert '验收模拟-01' in all_text and '验收模拟-02' in all_text, all_text[-1000:]
        for e in residuals:
            assert f'{e:+.3f}' in all_text, (e, all_text[-1000:])
        assert all(abs(p.rect.width - 210 * 72/25.4) < 1 for p in doc)

    mobile = browser.new_context(viewport={'width':360,'height':740},is_mobile=True,has_touch=True,device_scale_factor=1)
    phone = mobile.new_page()
    phone.on('pageerror', lambda e: errors.append(str(e)))
    phone.goto(root_url)
    upload(phone, saved)
    assert stored(phone)['trials'] == project['trials']
    assert trials(phone).evaluate_all("els => els.map(el=>el.getAttribute('data-trial'))") == trial_ids
    phone.locator('#parts').select_option('F07')
    old_grain = float(phone.locator('#grain').input_value())
    phone.locator('#rotate').tap()
    assert float(phone.locator('#grain').input_value()) == (old_grain+15)%180
    phone.locator('#calTab').tap()
    assert trials(phone).count() == 2 and phone.locator('#trend').inner_text() == trend
    assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth')
    trials(phone).first.locator('summary').tap()
    assert '0.018' in trials(phone).first.inner_text()
    phone.screenshot(path=out/'mobile-history-full.png',full_page=True)
    phone.locator('#historyList').scroll_into_view_if_needed()
    phone.screenshot(path=out/'mobile-history.png')
    phone.locator('#materialsTab').tap()
    assert phone.locator('#materials').is_visible()
    assert not errors, errors
    receipt = {'browser': browser.version, 'desktop': [1360,950], 'mobile': [360,740],
               'fixtures': '模拟验收输入，未实物试切', 'riskCases': risks, 'trend': trend,
               'predictions': [predict(12.5),predict(12)], 'residuals': residuals,
               'absoluteResidualDecrease': improvement, 'historyPdfPages': pages,
               'savedRounds': len(project['trials']), 'pageErrors': errors}
    (out/'results.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(receipt,ensure_ascii=False))
    mobile.close()
    desktop.close()


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path)
    args=parser.parse_args()
    with TemporaryDirectory(prefix='veneer-second-') as t:
        temp = Path(t)
        out=args.evidence or temp
        out.mkdir(exist_ok=True, parents=True)
        with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT))) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
                    try:
                        run(f'http://127.0.0.1:{server.server_port}/', browser, out, temp)
                    finally:
                        browser.close()
            finally:
                server.shutdown()
