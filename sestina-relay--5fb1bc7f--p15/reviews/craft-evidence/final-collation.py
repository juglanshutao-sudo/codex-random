"""From frozen project root, pass a fresh output directory."""
from pathlib import Path
import json,subprocess,sys,hashlib
from playwright.sync_api import sync_playwright
out=Path(sys.argv[1]).resolve();out.mkdir()
def cmd(*args,code=0):
    r=subprocess.run([sys.executable,*args],text=True,capture_output=True)
    assert r.returncode==code,r.stderr
    return r.stdout
def cli(*args):return cmd('relay.py',*args)
session=out/'pause.json'
cmd('examples/collation_case.py',session)
def audit(focus):
    return json.loads(cli('collate',session,focus,'--format','json'))
before=audit('word.A')
print('before',[(r['field'],r['status']) for r in before['rows']])
assert [r['field'] for r in before['rows'] if r['status']=='待修']==['II.2','IV.5','VI.6']
print('envoi roles',[(r['field'],[(v['source'],v['links']) for v in r['versions']]) for r in audit('envoi.profile')['rows']])
raw=json.loads(session.read_text())
cli('resolve',session,'II.2','--editor','Review editor','--text','Under the dark arch they heard the bell.')
after=audit('word.A')
assert [r['field'] for r in after['rows'] if r['status']=='待修']==['IV.5','VI.6']
row=next(r for r in after['rows'] if r['field']=='II.2')
print('after editing II.2',row)
assert row['versions'][-1]['credits']==['Review editor'] and row['versions'][-1]['value'].endswith('bell.')
for packet in raw['packets']:
    vv=next(v for v in row['versions'] if v['author']==packet['author'])
    if 'II.2' in packet['entries']: assert vv['value']==packet['entries']['II.2']
page=cli('collate',session,'word.A','--format','html')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    pg=browser.new_page(viewport=dict(width=390,height=844))
    pg.set_content(page);pg.get_by_role('link',name='II.2',exact=True).click()
    print('actual scroll destination',pg.evaluate("decodeURIComponent(location.hash)"),'viewport',pg.evaluate('[innerWidth,document.body.scrollWidth]'))
    assert pg.locator('[id="s-II.2"] table tr').count()==4
    browser.close()
cli('undo',session)
assert audit('word.A')==before
print('undo reset full displayed collation including all 9 rows; reopened through CLI')
