"""Touch-only retest. INPUT is the frozen site, OUTPUT an evidence directory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json, re, sys
from playwright.sync_api import sync_playwright

source, output = map(Path, sys.argv[1:3])
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *unused):
        pass
server = ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=source))
Thread(target=server.serve_forever,daemon=True).start()
result = {'frozen':'061ed81f009327898875ef157fba6d01d4265377','cases':{}}
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p = browser.new_page(viewport={'width':375,'height':667},is_mobile=True,has_touch=True,
                         device_scale_factor=1, locale='zh-CN')
    result.update(chromium=browser.version,viewport=p.viewport_size,errors=[])
    p.on('pageerror', lambda e: result['errors'].append(str(e)))
    p.goto('http://127.0.0.1:'+str(server.server_port))
    button=p.get_by_role
    def text(css):return p.locator(css).inner_text()
    def shot(name):p.screenshot(path=output/(name+'.png'))
    def chosen(swap,sale):
        button('button',name=re.compile('换'+('左' if swap=='L' else '右')+'两架')).tap()
        if sale=='-':p.locator('#decision').get_by_role('button',name=re.compile('暂缓交单|照此结算')).tap()
        else:p.locator('#decision').get_by_role('button',name=re.compile('^交'+sale)).tap()
    def board():
        return {k:text('#'+k) for k in ('beat','paid','phase','zones','decision','queue','orders')}
    def replay():
        button('button',name='回放 / 记录').tap()
        data={'code':p.get_by_label('回放码',exact=True).input_value(),'ledger':text('#ledger')}
        button('button',name='关闭弹窗').tap()
        return data
    def onscreen(css):
        box=p.locator(css).bounding_box()
        assert box and 0<=box['y'] and box['y']+box['height']<=667
        return box
    def inspect(label):
        lossboard=board(); lossreplay=replay()
        assert '本班失约' in lossboard['decision']
        button('button',name='回看分岔').tap()
        note=text('.fork-note')
        undo_n=int(re.search(r'撤销 (\d+) 拍',note).group(1))
        fork={'title':text('#dialog-title'),'sides':text('.fork-cards'),'note':note,
              'dialogBounds':p.locator('dialog').bounding_box(),'dialogOverflow':
              p.locator('dialog').evaluate('e=>({scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight})')}
        while button('button',name=re.compile('前一拍')).is_enabled():
            button('button',name=re.compile('前一拍')).tap()
        fork['prefix']=text('#fork-frame')
        assert '分岔前' in fork['prefix']
        route=[]
        while button('button',name=re.compile('后一拍')).is_enabled():
            button('button',name=re.compile('后一拍')).tap()
            frame=text('#fork-frame')
            move=re.search(r'换([左右])两架，(暂缓交单|交[^\n]+)',frame)
            assert move
            sale=move.group(2)
            route.append({'swap':{'左':'L','右':'R'}[move.group(1)],'sale':'-' if sale=='暂缓交单' else sale[1:],'frame':frame})
        assert '本班齐单' in route[-1]['frame']
        shot(label+'-alternate-complete')
        button('button',name='关闭弹窗').tap()
        assert board()==lossboard and replay()==lossreplay
        p.reload()
        same_after_reload=board()
        saved_after_reload=replay()
        assert same_after_reload==lossboard and saved_after_reload==lossreplay
        original=lossreplay['code'].split('/')
        undos=[]
        for i in range(undo_n):
            if i==0:button('button',name='撤销末拍').tap()
            else:button('button',name='↶ 撤销').tap()
            p.reload()
            r=replay()
            assert r['code']=='/'.join(original[:-i-1])
            undos.append(r)
        fork['undoCount']=undo_n
        for move in route:chosen(move['swap'],move['sale'])
        assert '本班齐单' in text('#decision')
        winboard=board(); winreplay=replay();p.reload()
        assert board()==winboard and replay()==winreplay
        shot(label+'-live-win')
        return {'loss':lossboard,'originalReplay':lossreplay,'fork':fork,'readFrames':route,
                'originalAfterClosingAndReloading':saved_after_reload,'undoneAndReloaded':undos,
                'liveWin':winboard,'liveWinReplay':winreplay}
    chosen('L','麦穗盏');chosen('L','-')
    button('button',name=re.compile('换左两架')).tap()
    p.locator('#decision').scroll_into_view_if_needed()
    due=text('#decision')
    assert '本拍截止 · 朱砂壶' in due
    due_button=button('button',name='交朱砂壶 · 本拍截止',exact=True)
    assert due_button.is_enabled()
    assert button('button',name='交潮纹瓶',exact=True).is_enabled()
    result['deadline']={'preview':board(),'visibleWarning':onscreen('.due-note'),
                        'visibleDueButton':onscreen('button[data-sale="C"]'),
                        'pageWidth':p.evaluate('document.documentElement.scrollWidth')}
    assert result['deadline']['pageWidth']==375
    shot('deadline-before-sale')
    button('button',name='交潮纹瓶',exact=True).tap()
    result['cases']['开印']=inspect('book1')
    p.get_by_role('combobox').select_option(label='03 · 迟交')
    for step in [('R','-'),('L','-'),('L','潮纹瓶'),('R','苔绿瓶')]:chosen(*step)
    result['cases']['迟交']=inspect('book3')
    assert not result['errors']
    (output/'browser-retest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    for name,c in result['cases'].items():
        print(name,c['originalReplay'],c['fork']['title'],c['fork']['undoCount'],c['liveWinReplay'])
    browser.close()
server.shutdown()
