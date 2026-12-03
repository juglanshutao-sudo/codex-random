"""Independent analytic rectangle, history migration and printable sheet checks."""
import json
import math
import re
import fitz

def review(browser,context,p,project,temp,out):
    evidence={}
    def click(id):p.locator('#'+id).click()
    def number(id,s):
        f=p.locator('#'+id);f.fill(str(s));f.press("Tab")
    serial=0
    def upload(page,doc,good=True):
        nonlocal serial
        serial+=1;name=f"review-{serial}.json"
        page.locator('#file').set_input_files({"name":name,"mimeType":"application/json","buffer":json.dumps(doc).encode()})
        msg=name if good else "打开失败"
        page.wait_for_function("t=>document.querySelector('#status').textContent.includes(t)",arg=msg)
    def grab(name,filename):
        with p.expect_download() as ev:click(name)
        ev.value.save_as(filename)
        return filename
    def rect(id,x,y=20,w=12,h=15):return {"id":id,"name":"review "+id,"wood":"maple","grain":25,
                                             "points":[[x,y],[x+w,y],[x+w,y+h],[x,y+h]]}
    first=json.loads((project/'examples/feather-060.veneer.json').read_text())
    base={**first,'name':'Independent trial','back':False,'regions':[], 'trials':[],
          'cal':{**first['cal'],'angle':0,'kerf':.4,'plane':'horizontal','observation':None}}
    results={}
    def run(name,s,expected):
        upload(p,s)
        risk=p.locator('#riskList li').all_text_contents()
        result=p.locator('#stage [data-risk]').evaluate_all("es=>es.map(e=>[e.dataset.risk,+e.getAttribute('cx'),+e.getAttribute('cy')])")
        assert [i[0] for i in result]==expected,(name,risk,result,expected)
        results[name]={'audit':p.locator('#audit').inner_text(),'findings':risk,'markers':result}
    for spacing,expected in ((.2,['merge','merge']),(.4,['touch','touch']),(2,[])):
        tmp={**base,'regions':[rect('F01',12),rect('F02',24+spacing)]}
        run(f'web_{spacing:.2f}',tmp,expected)
    deep={**base,'regions':[rect('F03',12),rect('F04',25)],'cal':{**base['cal'],'angle':25,'baseT':1.1}}
    run('deep_only',deep,['merge'])
    assert '底板' in results['deep_only']['findings'][0]
    edge={**deep,'regions':[rect('F11',1.05)],'cal':{**deep['cal'],'angle':45,'baseT':1.1,'inlayT':.05}}
    run('edge',edge,['boundary-break'])
    # Tolerate duplicate layers, independently check the cut lies beyond physical paper.
    assert all(x<0 for _,x,y in results['edge']['markers'])
    narrow={**base,'regions':[rect('F01',12),rect('F02',24.2)]}
    upload(p,narrow);click('riskTitle');p.screenshot(path=out/'front-risks.png',full_page=True)
    front=p.locator('#riskList li').all_text_contents();click('mirror')
    back=p.locator('#riskList li').all_text_contents()
    coord=lambda t:tuple(map(float,re.findall(r'\(([\-\d.]+), ([\-\d.]+)\)',t)[0]))
    for a,b in zip(map(coord,front),map(coord,back)):
        assert abs(a[0]+b[0]-136)<.011 and a[1]==b[1]
    click('calTab')
    p.locator('#trialLabel').fill('QA-A (simulated)');number('observation','.041')
    trialA=p.locator('#historyList li').count()
    assert trialA==1
    number('angle',10);assert p.locator('#observation').input_value()==''
    p.locator('#trialLabel').fill('QA-B (simulated)');number('observation','.301')
    expected=[(.4,.041),(.4-base['cal']['inlayT']*math.tan(math.radians(10)),.301)]
    saved=json.loads(grab('save',temp/'trials.json').read_text())
    for t,(pred,obs) in zip(saved['trials'],expected):
        assert math.isclose(t['predicted'],pred,abs_tol=1e-8) and t['observed']==obs,t
    assert len(saved['trials'])==2 and saved['trials'][0]['conditions']['angle']==0 and saved['trials'][1]['conditions']['angle']==10
    p.reload();click('calTab');assert p.locator('#historyList li').count()==2
    upload(p,saved);assert p.locator('#historyList li').count()==2
    bad=json.loads(json.dumps(saved));bad['trials'][0]['predicted']=999
    upload(p,bad,False);assert p.locator('#historyList li').count()==2
    history=p.locator('#historyList li').all_text_contents()
    click('output');assert '风险' in p.locator('#dialogBody').inner_text()
    html=grab('exportHtml',temp/'proof.html')
    pp=context.new_page();pp.set_content(html.read_text())
    titles=pp.locator('section h1').all_text_contents()
    assert any('风险' in t for t in titles) and any('历史' in t for t in titles)
    pages=fitz.open(stream=pp.pdf(path=out/'risk-and-trials.pdf',prefer_css_page_size=True),filetype='pdf')
    assert len(pages)==len(titles)
    last=pages[-1].get_text();assert 'QA-A' in last and 'QA-B' in last
    lines=[abs(i[1].x-i[2].x)*25.4/72 for path in pages[0].get_drawings() for i in path['items'] if i[0]=='l' and abs(i[1].y-i[2].y)<.01]
    ruler=min(lines,key=lambda val:abs(val-50));assert abs(ruler-50)<.04
    pages.close();pp.close()
    mobile=browser.new_context(viewport={'width':360,'height':740},has_touch=True,is_mobile=True)
    m=mobile.new_page();m.goto(p.url);upload(m,saved);m.locator('#calTab').tap();m.locator('#historyList summary').first.tap()
    assert m.evaluate("innerWidth==document.documentElement.scrollWidth")
    m.locator('#trialCount').scroll_into_view_if_needed();m.screenshot(path=out/'mobile-trials.png')
    mobile.close()
    # Legacy JSON with a valid observation remains meaningful.
    p.locator('dialog .close').click();old=dict(narrow);old.pop('trials');old['cal']={**narrow['cal'],'observation':.031}
    upload(p,old);assert p.locator('#historyList li').count()==1 and '旧版' in p.locator('#historyList').text_content()
    evidence.update(geometry=results,mirror=[front,back],trials=saved['trials'],history=history,print_pages=titles,scale_bar_mm=ruler,legacy_observation_migrated=True)
    return evidence
