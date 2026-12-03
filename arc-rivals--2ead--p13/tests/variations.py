"""Exercise parent/child state, real JSON downloads and import with fresh storage."""
import json, tempfile
from pathlib import Path
from browser import sync_playwright, expect, server, setup, play, attach, errors, url

def scenario(page):
    setup(page,'gift')
    for move in [[2,8],[4,6],[5,7]]:
        play(page,move)
    expect(page.locator('#turn')).to_contain_text('和棋')
    page.locator('#timeline button').first.click()
    page.locator('#branch').click()
    expect(page.locator('#turn')).to_contain_text('乙 · 套线手')
    play(page,[4,5])
    page.reload()
    expect(page.locator('#lineSelect option:checked')).to_have_text('变体 1 · 2 针 · 0 ∶ 0')
    expect(page.locator('#turn')).to_contain_text('甲 · 过线手')
    page.locator('#sourceLine').click()
    expect(page.locator('#lineSelect option:checked')).to_have_text('原谱 · 4 针 · 2 ∶ 2')
    expect(page.locator('#result')).to_contain_text('和棋')
    page.locator('#childLine').click()
    expect(page.locator('#timeline button').nth(1)).to_contain_text('4–5')
    for move in [[2,7],[6,8]]: play(page,move)
    expect(page.locator('#turn')).to_contain_text('过线手胜 1 分')

if __name__=='__main__':
    try:
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as scratch:
            b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--disable-dev-shm-usage'])
            page=b.new_page();attach(page);page.goto(url);scenario(page)
            with page.expect_download() as emitted:page.locator('#exportBook').click()
            target=Path(scratch)/'exported.json';emitted.value.save_as(target)
            saved=json.loads(target.read_text())
            assert saved['active']==1 and saved['lines'][1]['depth']==1
            assert saved['lines'][0]['state']['history']==[[1,3],[2,8],[4,6],[5,7]]
            assert saved['lines'][1]['state']['history']==[[1,3],[4,5],[2,7],[6,8]]
            sample=Path(__file__).resolve().parents[1]/'examples'/'sacrifice.json'
            sample.parent.mkdir(exist_ok=True)
            sample.write_bytes(target.read_bytes())
            fresh=b.new_page();attach(fresh);fresh.goto(url)
            fresh.locator('#importBook').set_input_files(target)
            expect(fresh.locator('#fileStatus')).to_contain_text('已载入 2 条')
            expect(fresh.locator('#turn')).to_contain_text('过线手胜 1 分')
            fresh.reload();fresh.locator('#sourceLine').click()
            expect(fresh.locator('#result')).to_contain_text('和棋')
            broken=json.loads(target.read_text());broken['lines'][1]['parent']=1
            fresh.locator('#importBook').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(broken).encode()})
            expect(fresh.locator('#fileStatus')).to_contain_text('当前绣谱已保留')
            expect(fresh.locator('#lineSelect option:checked')).to_contain_text('原谱 · 4 针 · 2 ∶ 2')
            fresh.locator('#childLine').click()
            assert fresh.locator('#lineSelect option').count()==2
            assert not errors,errors
            print(json.dumps({'source':saved['lines'][0]['state']['history'],'sourceScore':'2:2','forkDepth':1,
                'branch':saved['lines'][1]['state']['history'],'branchScore':fresh.locator('#crossScore').inner_text()+':'+fresh.locator('#nestScore').inner_text(),
                'checks':['reload during third turn','both lines retained','JSON downloaded and parsed','fresh browser context imported and reloaded',
                          'cyclic parent rejected without changing active line','returned to correct original and variation'],'pageErrors':errors},indent=2))
            b.close()
    finally:
        server.shutdown()
