"""Assertions for full-batch production proof handoff."""
import csv
import hashlib
import io
import json

def check_revision(page, browser, dest, url, initial, initial_bytes, revised_file):
    def do_revision(data, name, valid=True):
        page.locator('#revision-open').click()
        page.locator('#revision-file').set_input_files({'name':name,'mimeType':'text/csv','buffer':data})
        page.locator('#revision-submit').click()
        if valid:
            page.locator('#revision-dialog').wait_for(state='hidden')
        else:
            page.locator('#revision-error').get_by_text('SKU 重复',exact=False).wait_for()
            page.locator('#revision-dialog .close').click()
    def export(selector, filename):
        with page.expect_download() as token:
            page.locator(selector).click()
        token.value.save_as(dest/filename)
    revised=revised_file.read_bytes()
    do_revision(revised,'editions-revised.csv')
    assert '本轮消项 2' in page.locator('#handoff').inner_text()
    export('#json','handoff.json')
    export('#print','handoff.html')
    report=json.loads((dest/'handoff.json').read_text())
    change=report['revision']
    assert change['baseline_file']['sha256']==hashlib.sha256(initial_bytes).hexdigest()
    assert change['revised_file']['sha256']==hashlib.sha256(revised).hexdigest()
    assert change['range_file']['sha256']==report['files']['xml']['sha256']
    counts={'cleared':2,'open':3,'new_issues':0,'clean':2,'reference_changed':0,'not_returned':0,'added':0}
    assert change['counts']==counts
    coast=change['entries'][0]
    scan_change=next(c for c in coast['changes'] if c['field']=='scan_ean')
    assert scan_change=={'field':'scan_ean','before':'9780123401021','after':'9780123401014'}
    assert coast['no_longer_detected'][0]['matched_skus']==['COAST-PB']
    assert not coast['current_issues']
    reopened=browser.new_page(viewport={'width':1050,'height':900})
    reopened.goto(url+'export/handoff.html')
    assert reopened.locator('#revision-report .handoff-item').count()==7
    assert reopened.locator('article').count()==7
    assert all(v in reopened.locator('#revision-report').inner_text() for v in ['9780123401021','9780123401014',change['baseline_file']['sha256']])
    reopened.pdf(path=dest/'handoff.pdf',format='A4',prefer_css_page_size=True)
    reopened.close()
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=dest/'handoff-desktop.png',full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    page.screenshot(path=dest/'handoff-mobile.png',full_page=True)
    page.locator('#handoff summary').click()
    page.locator('#handoff .handoff-item').first.wait_for()
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    page.locator('#handoff summary').click()
    # A bad return is recoverable. A second valid return must still use the original baseline.
    do_revision(revised.replace(b'COAST-PB',b'COAST-HB'),'duplicate.csv',False)
    assert '本轮消项 2' in page.locator('#handoff').inner_text()
    rows=list(csv.DictReader(io.StringIO(revised.decode())))
    rows[0]['binding']='改稿登记为线装'
    rows[2]['scan_ean']=''
    rows=[row for row in rows if row['sku']!='ISLE-HB']
    rows.append({**rows[0],'sku':'NEW-01','title':'补入版次','registered_isbn':'','cover_isbn':'','scan_ean':''})
    stream=io.StringIO()
    writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    do_revision(stream.getvalue().encode(),'mixed-return.csv')
    assert '登记基准变更' in page.locator('#detail').inner_text()
    export('#json','mixed-return.json')
    mixed=json.loads((dest/'mixed-return.json').read_text())['revision']
    assert mixed['baseline_file']==change['baseline_file']
    by_sku={r['sku']:r for r in mixed['entries']}
    expected={'COAST-HB':'reference_changed','COAST-PB':'cleared','FIELD-01':'new_issues','ISLE-HB':'not_returned','NEW-01':'added'}
    assert all(by_sku[k]['status']==status for k,status in expected.items())
    missing=by_sku['ISLE-HB']
    assert missing['current_issues'] is None and missing['previous_issues'] and not missing['no_longer_detected']
    assert mixed['counts']['cleared']==1
    return {'revision_counts':counts,'first_scan_change':scan_change,'reopened_handoff_rows':7,
            'unreturned_is_not_cleared':True,'second_return_uses_initial_file':True,
            'duplicate_return_preserves_batch':True,'mixed_return_statuses':expected}

