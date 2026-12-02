"""Exercise the actual offline UI on desktop and touch; outputs only to argument path."""
from pathlib import Path
import json,sys,shutil,threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from playwright.sync_api import expect, sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=True)
def review_cases(browser,url):
    """Play the two independently chosen final-lot limits from one exported position."""
    ctx=browser.new_context(viewport={'width':1060,'height':1160},accept_downloads=True)
    page=ctx.new_page();page.goto(url)
    def state(page):
        return page.evaluate("JSON.parse(localStorage.getItem('last-lot-catalogue-v1'))")
    def load(page,path):
        page.locator('[data-open="session"]').first.click()
        page.locator('#import').set_input_files(path)
        page.wait_for_function("!document.querySelector('dialog').open")
    def take(page,name):
        page.locator('[data-open="session"]').first.click()
        with page.expect_download() as download:
            page.locator('[data-session="export"]').click()
        download.value.save_as(OUT/name);page.keyboard.press('Escape')
    def play_lot(page,cap):
        while not page.locator('[data-act="next"]').count():
            bid=page.locator('[data-act="bid"]')
            value=int(bid.inner_text().split()[1])
            if bid.is_enabled() and value<=cap:bid.click()
            else:page.locator('[data-act="pass"]').click()
        page.locator('[data-act="next"]').click()
    def events(page):
        return [row.replace('\n',' ') for row in page.locator('.bid-book li').all_inner_texts()]
    load(page,ROOT/'evidence'/'first-pass-v1.json')
    page.reload();frozen=state(page)
    expected=['01 你 退出本件']+[f'{i+1:02} '+('陶研社' if i%2 else '器形室')+f' 举牌 {i} 枚' for i in range(1,12)]+['13 器形室 退出本件']
    page.locator('[data-history="0"]').click()
    actual=events(page)
    assert actual==expected,(actual,expected)
    page.keyboard.press('Escape')
    page.locator('[data-open="session"]').first.click();page.locator('[data-open="replay"]').last.click()
    page.locator('[data-step="1"]').click()
    assert events(page)==expected
    assert '陶研社 · 11 枚成交' in page.locator('.catalog-item').inner_text()
    assert '25 枚 → 12 分' in page.locator('#modal-body').inner_text()
    page.screenshot(path=OUT/'replay-13.png')
    page.locator('[data-step="-1"]').click();assert not events(page)
    page.locator('#replay-round').select_option(label='LOT 01 · 潮汐瓶')
    assert events(page)==expected
    page.keyboard.press('Escape');assert state(page)==frozen
    page.locator('[data-act="next"]').click()
    for cap in [8,7,8,12,7,1,6]:play_lot(page,cap)
    take(page,'last-decision.json')
    records={}
    for cap,scores in [(8,[17,33,22]),(23,[26,25,22])]:
        branch=browser.new_context(viewport={'width':1280,'height':900},accept_downloads=True)
        other=branch.new_page();other.goto(url);load(other,OUT/'last-decision.json')
        if cap==23:assert '拿下本件即成一套' in other.locator('.mandate').inner_text()
        play_lot(other,cap)
        assert other.locator('.final').is_visible()
        outcome=other.evaluate("""() => {const s=Lot.restore(JSON.parse(localStorage.getItem('last-lot-catalogue-v1')));
          return {cash:s.cash,scores:Lot.seats.map((_,i)=>Lot.live(s,i).total),last:s.sales.at(-1),collection:s.items[0]}}""")
        assert outcome['scores']==scores
        a=state(other);name=f'close-{cap}.json';take(other,name)
        if cap==23:
            assert '12 枚 → 6 分' in other.locator('.final').inner_text()
            tile=other.get_by_role('button',name='查看朱月罐竞价簿')
            assert '成套 +9' in tile.inner_text()
            tile.click()
            assert other.locator('#book-round').input_value()=='8'
            other.locator('#book-round').select_option('0');assert events(other)==expected
            other.locator('[data-history="1"]').last.click();assert other.locator('#book-round').input_value()=='1'
            other.keyboard.press('Escape')
            other.screenshot(path=OUT/'final-decisive.png')
        displayed_scores={row.locator('b').inner_text():int(row.locator('strong').inner_text().split()[0])
                          for row in other.locator('.result-row').all()}
        seats=['你','陶研社','器形室']
        assert [displayed_scores[seat] for seat in seats]==scores
        other.locator('[data-open="replay"]').first.click()
        balance=[36,36,36]
        for round_index in range(9):
            other.locator('#replay-round').select_option(index=round_index+1)
            bids=other.locator('.bid-book li').all()
            leader=None;high=0;left=set()
            for row in bids:
                seat=seats.index(row.locator('b').inner_text())
                assert seat not in left
                price=row.locator('strong')
                if price.count():
                    amount=int(price.inner_text())
                    assert high<amount<=balance[seat]
                    leader,high=seat,amount
                else:
                    left.add(seat)
            if leader is not None:
                balance[leader]-=high
                assert f'{seats[leader]} · {high} 枚成交' in other.locator('.catalog-item').inner_text()
            for seat,cash in enumerate(balance):
                assert f'{cash} 枚 → {cash//2} 分' == other.locator('tbody tr').nth(seat).locator('td').nth(3).inner_text()
        assert balance==outcome['cash'] and len(events(other))==len(outcome['last']['trail'])
        other.locator('[data-step="last"]').click()
        assert '最终结算' in other.locator('#modal-body').inner_text()
        other.keyboard.press('Escape');assert state(other)==a
        other.reload();assert other.locator('.final').is_visible()
        records[str(cap)]=outcome;branch.close()
    result={'seed':frozen['seed'],'importedV1FirstLot':actual,'cashConversion':'25 枚 → 12 分','finalCaps':records}
    (OUT/'review-cases.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    ctx.close()

def check(p,url):
    browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    desktop=browser.new_context(viewport={'width':1280,'height':900},accept_downloads=True)
    page=desktop.new_page()
    failures=[];requests=[]
    page.on('pageerror',lambda exc:failures.append(str(exc)))
    page.on('request', lambda req:requests.append(req.url))
    page.goto(url);page.locator('.plate img').wait_for()
    page.evaluate('Promise.all(Array.from(document.images,i=>i.decode()))')
    page.screenshot(path=OUT/'desktop.png')
    page.get_by_role('button',name='玩法',exact=True).click();assert page.get_by_role('dialog').is_visible()
    page.keyboard.press('Escape');assert not page.get_by_role('dialog').is_visible()
    page.locator('[data-act="jump"]').click()
    assert '你 3' in page.locator('.bid-trail').inner_text()
    saved=page.evaluate("localStorage.getItem('last-lot-catalogue-v1')")
    page.reload();assert page.evaluate("localStorage.getItem('last-lot-catalogue-v1')")==saved
    page.locator('[data-open="session"]').first.click()
    with page.expect_download() as down:page.locator('[data-session="export"]').click()
    down.value.save_as(OUT/'mid-sale.json')
    page.locator('#seed').fill('DIFFERENT');page.locator('[data-session="restart"]').click()
    assert page.locator('#code').text_content()=='DIFFERENT'
    page.locator('[data-open="session"]').first.click()
    page.locator('#import').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"format":"bad"}'})
    expect(page.locator('#message')).to_contain_text('导入失败')
    page.locator('#import').set_input_files(OUT/'mid-sale.json')
    page.wait_for_function("!document.querySelector('dialog').open")
    assert page.locator('#code').text_content()=='KILN-007'
    assert '你 3' in page.locator('.bid-trail').inner_text()
    while not page.locator('.final').count():
        next_button=page.locator('[data-act="next"]')
        if next_button.count():
            next_button.click();continue
        act=page.evaluate("""() => {
          const s=Lot.restore(JSON.parse(localStorage.getItem('last-lot-catalogue-v1')));
          const id=s.order[s.round],l=Lot.lots[id],counts=Lot.live(s,0).counts;
          const future=s.order.slice(s.round+1).filter(k=>Lot.lots[k].glaze===l.glaze).length;
          const option=counts[l.glaze]===Math.min(...counts)?(future?2:4):0;
          const ceiling=Math.floor(1.85*Math.max(l.base+option,Lot.marginal(s,0,id)));
          return s.price+1<=Math.min(s.cash[0],ceiling)?'bid':'pass';
        }""")
        page.locator('[data-act="'+act+'"]').click()
    page.screenshot(path=OUT/'final.png')
    page.locator('[data-open="replay"]').first.click();page.locator('[data-step="1"]').click()
    assert '第 1 /' in page.locator('#modal-body').inner_text()
    page.locator('[data-step="last"]').click();assert '最终结算' in page.locator('#modal-body').inner_text()
    page.keyboard.press('Escape');page.locator('[data-open="session"]').first.click()
    with page.expect_download() as down:page.locator('[data-session="export"]').click()
    down.value.save_as(OUT/'final-sale.json')
    page.keyboard.press('Escape')
    full=page.evaluate("""() => {const s=Lot.restore(JSON.parse(localStorage.getItem('last-lot-catalogue-v1')));return {seed:s.seed,sales:s.sales,scores:Lot.seats.map((_,i)=>Lot.live(s,i)),cash:s.cash};}""")
    (OUT/'played-market.json').write_text(json.dumps(full,ensure_ascii=False,indent=2)+'\n')
    mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce')
    m=mobile.new_page();m.goto(url);m.evaluate('Promise.all(Array.from(document.images,i=>i.decode()))')
    assert m.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert m.locator('[data-act="bid"]').bounding_box()['y']<800
    for selector in ['.next-preview','[data-act="bid"]','[data-act="pass"]']:
        box=m.locator(selector).bounding_box();assert box['y']+box['height']<844 and box['height']>=40
    assert '下一套还缺' in m.locator('.mandate').inner_text()
    m.screenshot(path=OUT/'mobile.png')
    m.locator('.next-preview').tap();assert m.locator('.catalog-item').count()==9
    m.locator('#close').tap()
    m.locator('[data-act="bid"]').tap();m.locator('[data-act="pass"]').tap()
    assert m.locator('[data-act="next"]').is_visible()
    m.locator('[data-act="next"]').tap();m.locator('.next-preview').tap()
    assert m.locator('.catalog-item').count()==9
    assert not failures and all(u.startswith(url.rsplit('/',1)[0]+'/') for u in requests)
    print(f'Chromium {browser.version}; desktop 1280×900, mobile 390×844; 9 sales; export/import/replay/offline OK')
    review_cases(browser,url)
    browser.close()
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=ROOT)) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw: check(pw,f'http://127.0.0.1:{server.server_port}/index.html')
    server.shutdown()
