"""Invoked against the same browser by the integration harness."""
from pathlib import Path
import json
import tempfile

def check(page):
    def text(id): return page.locator('#'+id).inner_text()
    page.locator('#reset').click()
    page.locator('#offset').fill('-2')
    page.locator('#path').select_option('1')
    page.locator('#next').click()
    page.locator('#unit').select_option('cm')
    page.locator('#path').select_option('1')
    page.locator('#next').click()
    assert '185.891' in text('longest')
    assert '309.819' in text('budget')
    before=(text('current'),text('spec'),page.locator('#path').input_value())
    page.reload()
    assert (text('current'),text('spec'),page.locator('#path').input_value())==before
    with tempfile.TemporaryDirectory() as tmp:
        with page.expect_download() as wait:
            page.locator('#export').click()
        file=Path(tmp)/'cut.json';wait.value.save_as(file)
        doc=json.loads(file.read_text())
        assert doc['offset']==-2 and doc['step']==1 and doc['unit']=='cm'
        page.locator('#width').fill('0')
        assert page.locator('#export').is_disabled()
        page.locator('#revert').click()
        assert (text('current'),text('spec'),page.locator('#path').input_value())==before
        page.locator('#width').fill('')
        page.reload()
        assert text('current')==before[0]
        page.locator('#reset').click()
        page.locator('#upload').set_input_files(str(file))
        page.wait_for_function("document.querySelector('#offset').value==='-2'")
        assert text('spec')==before[1]
        for bad in ['{',json.dumps(dict(doc,step=99)),json.dumps(dict(doc,width=-2)),json.dumps(dict(doc,version=7)),'x'*34000]:
            page.locator('#upload').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':bad.encode()})
            page.wait_for_function("document.querySelector('#upload').value===''")
            assert '保留' in text('filemsg') and text('current')==before[0]
        page.evaluate("localStorage.setItem('bias-tube-studio.project.v1','{')")
        page.reload()
        assert page.locator('#offset').input_value()=='1' and '本机方案无法读取' in text('filemsg')
    print('Reload, valid JSON export/import, restored row, two invalid edits, five damaged imports and corrupt local storage passed.')
