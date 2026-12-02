"""P11 V2/V3 black-box checks on the observed browser state and downloaded JSON."""
from pathlib import Path
import json,math,os,tempfile
from playwright.sync_api import sync_playwright
from verify_ui import BASE,OUT,open_app,fetch

def imported(page,d):
    page.set_input_files('#file',dict(name='editor.json',mimeType='application/json',buffer=json.dumps(d).encode()))
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('已打开')")
def regress(page,folder):
    d=json.loads((BASE/'examples/estuary.json').read_text())
    d['cards']=d['cards'][:1]
    d['cards'][0]['lines']['shore']['left']=42
    result={}
    for edge in [37,72,0]:
        open_app(page)
        d['layers'][1]['base']=edge
        imported(page,d)
        page.click('#add')
        pair=lambda:[int(page.input_value(k)) for k in ('#pA','#pB')]
        forward=page.locator('#result .measure').filter(has_text='河岸').inner_text()
        assert pair()==[0,1] and f'最差 {abs(37-edge)} mm' in forward,forward
        page.select_option('#pA','1')
        reverse=page.locator('#result .measure').filter(has_text='河岸').inner_text()
        assert pair()==[1,0] and f'最差 {abs(edge-42)} mm' in reverse,reverse
        file=folder/'new.json'
        fetch(page,'#save',file)
        saved=json.loads(file.read_text())
        assert saved['cards'][-1]['lines']['shore']['mid']==edge,saved['cards'][-1]
        open_app(page);imported(page,saved);assert page.locator('.card').count()==2
        result[str(edge)]=dict(forward=forward,reverse=reverse,mid=saved['cards'][-1]['lines']['shore']['mid'],reopened=True)
    legacy=saved
    legacy['layers'][1]['base']=72
    c=legacy['cards'][-1]['lines']['shore']
    c.update(left=72,right=72,mid=72+4*math.sin(1))
    open_app(page);imported(page,legacy)
    assert '已恢复 1 条' in page.inner_text('#status')
    file=folder/'recovered.json'
    fetch(page,'#save',file)
    assert json.loads(file.read_text())['cards'][-1]['lines']['shore']['mid']==72
    c['mid']=79
    page.set_input_files('#file',dict(name='wrong.json',mimeType='application/json',buffer=json.dumps(legacy).encode()))
    page.wait_for_function("document.querySelector('#status').textContent.includes('未更改')")
    result['legacy_signature_recovered']=True
    result['unrelated_invalid_height_rejected']=True
    return result

def changes(page,folder):
    deck=json.loads((BASE/'examples/cut-drift.json').read_text())
    open_app(page)
    imported(page,deck)
    page.select_option('#feature','shore')
    page.fill('#rs','.1')
    page.click('#edit button.primary')
    assert '2 → 0 / 6' in page.inner_text('#revisionCounts')
    fetch(page,'#changeExport',OUT/'revision-delta.json')
    data=json.loads((OUT/'revision-delta.json').read_text())
    assert [(r['ai'],r['bi']) for r in data['changes']]==[(0,1),(0,2)]
    for r in data['changes']:
        s=deck['cards'][r['bi']]['lines']['shore']['ls']
        for state,t in [('prior',1),('current',.1)]:
            # Independent brute-force on both signed cut axes.
            measured=max(abs(t*x/10-s*y/10) for x in range(-8,9) for y in range(-8,9))
            assert math.isclose(measured,r[state]['gap'],abs_tol=1e-10)
            assert r[state]['nominal']==0
    for width in [1280,390]:
        page.set_viewport_size(dict(width=width,height=844))
        page.select_option('#changedPair','1')
        assert '0.08 mm' in page.inner_text('#readings')
        page.select_option('#changedPair','0')
        assert '1.44 mm' in page.inner_text('#readings') and '0.72 mm' in page.inner_text('#readings')
        page.locator('#revision').screenshot(path=OUT/f'revision-{width}.png')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.locator('.editor>details').locator('summary').click()
    page.fill('#tol','.7')
    page.locator('#settings button').click()
    assert '0 → 1 / 6' in page.inner_text('#revisionCounts')
    assert '0.75 mm' in page.inner_text('#readings') and '0.7 mm' in page.inner_text('#readings')
    page.select_option('#present','0')
    assert '缺少标注' in page.inner_text('#readings')
    page.click('#shuffle')
    assert page.locator('#revision').is_hidden()
    return dict(pair=[0,1],cut_mm=.8,nominal_before_after_mm=[0,0],worst_before_after_mm=[1.44,.72],
                mismatched_pairs_before_after=[2,0],changed_directed_contours=2,sample_points_per_geometry=289,
                tolerance_only_transition=[.75,.7],tolerance_only_failures=[0,1],missing_label_checked=True)

if __name__=='__main__':
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as folder:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),args=['--no-sandbox','--disable-crashpad-for-testing'])
        page=b.new_page(viewport={'width':1280,'height':900},device_scale_factor=1)
        result=regress(page,Path(folder))
        (OUT/'v2-regression.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        v3=changes(page,Path(folder))
        (OUT/'v3-browser.json').write_text(json.dumps(v3,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(dict(V2=result,V3=v3),ensure_ascii=False,indent=2))
        b.close()
