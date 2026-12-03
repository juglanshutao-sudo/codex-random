"""Exercise the offline interface and capture the post-operation state."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
options = argparse.ArgumentParser()
options.add_argument('output', type=Path)
out = options.parse_args().output
out.mkdir(exist_ok=True, parents=True)
server = ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which('chromium'), args=['--no-sandbox'])
    for name, width, height in [('desktop', 1280, 900), ('mobile', 390, 844)]:
        page = browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://127.0.0.1:%d/index.html' % server.server_port)
        assert page.locator('#rel').inner_text() == '2'
        assert page.locator('#abs').inner_text() == '10'
        page.locator('#target').fill('.9')
        page.locator('#limit').fill('24')
        page.locator('#form button').press('Enter')
        assert page.locator('#rel').inner_text() == '4'
        assert page.locator('#abs').inner_text() == '23'
        assert page.evaluate('document.documentElement.scrollWidth') <= width
        page.screenshot(path=str(out/(name+'.png')))
        page.locator('#preset').select_option('checker')
        assert 'Negative estimates' in page.locator('#state').inner_text()
        page.locator('#scores').fill('2,\n2,3')
        page.locator('#form button').click()
        assert 'Missing' in page.locator('#state').inner_text()
        assert page.locator('#results').is_hidden()
        page.locator('#preset').select_option('additive')
        assert page.locator('#results').is_visible()
        # Check the reviewer's repeated-row counterexamples through the public UI.
        for line, n in [('0,.1,.2',7),('0,1,4',15),('.1,.2',3)]:
            page.locator('#scores').fill('\n'.join([line]*n))
            page.locator('#form button').click()
            assert "Undefined" in page.locator('#relDetail').inner_text()
            assert "Unreachable" in page.locator('#absDetail').inner_text()
        page.locator('#preset').select_option('published')
        page.locator('#target').fill('.8')
        page.locator('#limit').fill('200')
        page.locator('#form button').click()
        page.locator('#sensitivity summary').click()
        page.locator('#sensitivityRows tr').nth(6).wait_for()
        assert page.locator('#sensitivityRows tr').count() == 7
        assert page.locator('#sensitivityRows tr').last.inner_text().split()[-2:] == ['25','80']
        with page.expect_download() as download:
            page.locator('#download').click()
        download.value.save_as(out/(name+'-sensitivity.csv'))
        assert (out/(name+'-sensitivity.csv')).read_bytes() == (root/'evidence/v3/published-sensitivity.csv').read_bytes()
        page.locator('#sensitivity summary').evaluate("el=>el.scrollIntoView({block:'start'})")
        page.screenshot(path=str(out/(name+'-sensitivity.png')))
        page.locator('#preset').select_option('checker')
        assert 'Too few levels' in page.locator('#sensitivityRows').inner_text()
        page.locator('#scores').fill((root/'examples/mixed-scale.csv').read_text())
        page.locator('#form button').click()
        assert page.locator('#sensitivityRows tr').count() == 6
        assert 'Outside numeric range' in page.locator('#sensitivityRows tr').nth(4).inner_text()
        assert page.locator('#sensitivityRows tr').last.inner_text().split()[-2:] == ['1','3']
        with page.expect_download() as download:
            page.locator('#download').click()
        download.value.save_as(out/(name+'-mixed-scale.csv'))
        assert (out/(name+'-mixed-scale.csv')).read_bytes() == (root/'evidence/v4/mixed-scale.csv').read_bytes()
        page.locator('#sensitivity summary').evaluate("el=>el.scrollIntoView({block:'start'})")
        page.screenshot(path=str(out/(name+'-mixed-scale.png')))
        page.locator('#preset').select_option('additive')
        for target,expected in [('0.8','2'),('0.80000000000000001','3')]:
            page.locator('#target').fill(target)
            page.locator('#form button').click()
            assert page.locator('#abs').inner_text()==expected
            assert f'Target {target} ·' in page.locator('#meta').inner_text()
            assert page.locator('#sensitivityRows tr').first.inner_text().split()[-1]==expected
            with page.expect_download() as d:
                page.locator('#download').click()
            d.value.save_as(out/(name+'-target-'+expected+'.csv'))
            from csv import DictReader
            with (out/(name+'-target-'+expected+'.csv')).open() as stream:
                baseline=next(DictReader(stream))
                assert baseline['target']==target and baseline['Phi_min_panel']==expected
        page.locator('#abs').evaluate("el=>el.scrollIntoView({block:'center'})")
        page.screenshot(path=str(out/(name+'-target.png')))
        for target in ('1e-255','1e-400','0.1e-399','.'+'0'*249+'1e-400'):
            page.locator('#target').fill(target)
            page.locator('#form button').click()
            assert page.locator('#abs').inner_text()=='1'
            with page.expect_download() as dl:
                page.locator('#download').click()
            dl.value.save_as(out/(name+'-roundtrip.csv'))
            with (out/(name+'-roundtrip.csv')).open() as stream:
                replay=next(DictReader(stream))['target']
            assert replay==target and len(replay)<=256
            page.locator('#target').fill(replay)
            page.locator('#form button').click()
            assert page.locator('#abs').inner_text()=='1'
            assert page.locator('#sensitivityRows tr').first.inner_text().split()[-1]=='1'
            assert replay in page.locator('#meta').inner_text()
            assert page.evaluate('document.documentElement.scrollWidth') <= width
        page.locator('#target').fill('1e-400')
        page.locator('#form button').click()
        page.locator('#abs').evaluate("el=>el.scrollIntoView({block:'center'})")
        page.screenshot(path=str(out/(name+'-roundtrip.png')))
        assert not errors, errors
        print(name, width, height, 'target=.9 => 4 and 23; negative, missing, recovery pass')
        page.close()
    browser.close()
server.shutdown()
server.server_close()
