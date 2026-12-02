"""Exercise counterfactual forks on desktop and touch in the actual browser."""
import json, os, shutil
from playwright.sync_api import sync_playwright
from browser import site

def order(page, action):
    page.locator(f'.act[data-act="{action}"]').click()
    page.get_by_role('button',name='Issue order').click()

def ledger(page):
    page.get_by_role('button',name='Season ledger',exact=True).click()
    page.get_by_role('button',name='Compare an order').click()

def check():
    with site() as url, sync_playwright() as pw:
        chromium=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
        opts={'executable_path':chromium} if chromium else {}
        br=pw.chromium.launch(args=['--no-sandbox'],**opts)
        desktop=br.new_context(viewport={'width':1440,'height':980})
        p=desktop.new_page()
        errors=[]
        p.on('pageerror',lambda err:errors.append(str(err)))
        p.goto(url)
        for action in ['draw','draw','draw','flush','flush','flush']:
            order(p,action)
        ledger(p)
        assert p.get_by_role('dialog',name='Compare an order').is_visible()
        assert p.get_by_role('heading',name='A broken charter').is_visible()
        assert p.get_by_role('cell',name='12',exact=True).is_visible()
        p.get_by_label('Alternative work').focus()
        p.keyboard.press('End')
        assert p.get_by_label('Alternative work').input_value()=='mend'
        assert p.get_by_role('heading',name='A green inheritance',exact=True).last.is_visible()
        p.keyboard.press('Home')
        assert p.get_by_label('Alternative work').input_value()=='flush'
        assert p.get_by_label('Alternative work').evaluate('(e)=>e===document.activeElement')
        p.screenshot(path='evidence/fork-desktop.png')
        p.get_by_text('W6',exact=True).last.click()
        assert 'Changed seats: Salt guild' in p.locator('#dialogBody').inner_text()
        p.get_by_role('button',name='Continue this fork').click()
        p.get_by_role('button',name='Back to comparison').click()
        p.keyboard.press('Escape')
        assert p.get_by_role('heading',name='A green inheritance',exact=True).is_visible()
        ledger(p)
        p.get_by_role('button',name='Continue this fork').click()
        p.get_by_role('button',name='Use alternative season').click()
        p.reload()
        assert p.get_by_role('heading',name='A broken charter',exact=True).is_visible()
        mobile=br.new_context(viewport={'width':360,'height':780},has_touch=True,is_mobile=True,device_scale_factor=1)
        m=mobile.new_page()
        m.on('pageerror',lambda err:errors.append(str(err)))
        m.goto(url)
        for action in ['draw','mend','mend','mend','mend']:
            order(m,action)
        ledger(m)
        assert m.get_by_role('heading',name='Stops before week 4').is_visible()
        assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
        assert m.locator('#modal').evaluate('(d)=>d.scrollWidth===d.clientWidth')
        m.screenshot(path='evidence/fork-mobile.png')
        m.get_by_role('button',name='Continue this fork').tap()
        m.get_by_role('button',name='Use alternative season').tap()
        assert m.get_by_text('Week 04',exact=True).is_visible()
        assert m.locator('.act[data-act="mend"]').is_disabled()
        order(m,'draw')
        m.reload()
        assert m.get_by_text('Week 05',exact=True).is_visible()
        ledger(m)
        m.get_by_label('Change an issued week').select_option('4')
        assert m.get_by_text('Drawing salt was the only affordable work.',exact=False).is_visible()
        assert m.get_by_label('Alternative work').is_disabled()
        assert not errors,errors
        print(json.dumps({'browser':br.version,'desktop':'1440x980','mobile':'360x780','keyboard_selected_alternative':True,'focus_after_select':True,'named_dialog':True,'divergent_ending':'A broken charter','changed_final_seat':'Salt guild','preview_preserves_original':True,'adopted_ending_after_reload':'A broken charter','blocked_prior_order_week':4,'continued_fork_saved_week':5,'single_affordable_order_handled':True,'horizontal_overflow':False,'browser_errors':errors},indent=2))
        br.close()
if __name__=='__main__':
    check()
