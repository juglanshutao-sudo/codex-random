"""Observe editable preview, cancel, commit, undo and stored action receipts."""
import json
from review_porters import frames_for

def review(browser,context,p,project,temp,out):
    rows=json.loads((project/"levels.mjs").read_text().split("=",1)[1].strip().rstrip(";"))
    result={}
    for name,phone in [('keys',False),('touch',True)]:
        ctx=browser.new_context(viewport={'width':360 if phone else 1360,'height':740 if phone else 900},is_mobile=phone,has_touch=phone)
        pg=ctx.new_page();pg.goto(p.url+('demo.html' if phone else ''))
        def press(id):
            a=pg.locator('#'+id);(a.tap if phone else a.click)()
        def act(ch):
            b=pg.locator('[data-act='+ch+']')
            if phone:b.tap()
            else:pg.keyboard.press(dict(R='ArrowRight',U='ArrowUp',W='Space',D='ArrowDown')[ch])
        def txt(id):return pg.locator('#'+id).inner_text()
        def data():return pg.evaluate("JSON.parse(localStorage.getItem('sundown-porters-campaign-1'))")
        def export_current():
            press('logBtn')
            with pg.expect_download() as dl:press('download')
            f=temp/f'{name}-actions.json';dl.value.save_as(f)
            pg.locator('#log .close').click();return json.loads(f.read_text())
        act('R');act('R');assert '东南 石柱1 → 南 石柱2' in txt('message') and '南 石柱2 → 西南 无遮阴' in txt('forecast')
        before=data();press('trialToggle');act('W')
        assert txt('trialVerdict')=='下拍曝光' and txt('beat')=='行动 02 拍' and data()==before
        trial=txt('trialDetails')
        if not phone:pg.screenshot(path=out/'desktop-wait-preview.png',full_page=True)
        if phone:press('cancelTrial')
        else:pg.keyboard.press('Escape')
        assert data()==before
        press('trialToggle');act('W')
        if phone:press('commitTrial')
        else:pg.keyboard.press('Enter')
        assert txt('beat')=='行动 03 拍' and '下拍曝光' in txt('message')
        receipt=export_current();assert receipt['frames']==frames_for(rows[0],'RRW')
        press('undo');assert data()==before
        pg.locator('#yards').select_option('3')
        # Selecting a native select leaves focus there, so give directions to the canvas.
        pg.locator('#scene').focus()
        press('trialToggle');act('U')
        assert txt('trialVerdict')=='受阻' and pg.locator('#commitTrial').is_disabled()
        press('cancelTrial')
        if not phone:pg.locator('#scene').focus()
        act('W');act('D')
        prior=data();press('trialToggle');act('R')
        post=txt('postRoute');details=txt('trialDetails')
        assert '推前 C4 → 推后 D4' in post and '西北 石柱3 → 北 石柱5' in details
        after_picture=pg.locator('#scene').screenshot()
        if phone:
            pg.evaluate("window.scrollTo(0,0)");pg.screenshot(path=out/'touch-push-preview.png',full_page=True)
        press('geometry');assert '推前柱位' in txt('mapState') and pg.locator('#scene').screenshot()!=after_picture
        assert data()==prior
        pg.reload();assert data()==prior and not pg.locator('#trialPanel').is_visible()
        pg.locator('#scene').focus();press('trialToggle');act('R')
        press('commitTrial');assert '第 03 拍' in txt('message') and '西北 石柱3 → 北 石柱5' in txt('message')
        pushed=export_current();assert pushed['actions']=='WDR' and pushed['frames']==frames_for(rows[3],'WDR')
        press('undo');assert data()==prior
        result[name]={'wait':trial,'post_change':post,'decision':details,'pushed':pushed['frames'][-1],
                      'cancel_kept_save':True,'reload_discarded_preview':True,'undo_restored_prior':True,'width':pg.evaluate('[innerWidth,document.documentElement.scrollWidth]')}
        ctx.close()
    return {'independent_preview':result}
