import re
from playwright.sync_api import expect
def choose(p,who): p.locator('#roster button[data-id="'+who+'"]').click()
def sign(p,who,version=None):
 choose(p,who);p.locator('#sign').click();p.locator('[name=source]').fill('Independent synthetic reply '+who)
 if version:p.locator('[name=replyVersion]').fill(version)
 p.locator('#dialog form button').click()
save(pg,'#slip','initial-slip.txt')
oldver=re.search(r'LC-A/CR1-[A-Z0-9]+',(out/'initial-slip.txt').read_text())[0]
sign(pg,'LC-A',oldver);sign(pg,'TY')
pg.reload();expect(pg.locator('#progress')).to_contain_text('4 / 4')
pg.locator('#export').click();save(pg,'#final','before-final.txt')
b=ctx.new_page();b.goto(url);choose(b,'LC-A');b.locator('[value=validation]').check()
expect(pg.locator('#final')).to_be_disabled();expect(pg.locator('#evidence')).to_be_disabled()
expect(pg.locator('#preview')).to_contain_text('DRAFT')
pg.get_by_label('按角色').check();save(pg,'#draft','changed-draft.txt')
assert 'Validation: 林澈 [LC-A]' in (out/'changed-draft.txt').read_text()
pg.screenshot(path=out/'pending-cross-tab.png')
save(b,'#slip','changed-slip.txt');ver=re.search(r'LC-A/CR1-[A-Z0-9]+',(out/'changed-slip.txt').read_text())[0]
assert oldver!=ver
sign(b,'LC-A',oldver);assert b.locator('#dialog-error').inner_text();print('Wrong reply rejected:',b.locator('#dialog-error').inner_text())
b.locator('[name=replyVersion]').fill(ver);b.locator('#dialog form button').click()
expect(pg.locator('#final')).to_be_enabled();save(pg,'#final','reconciled-final.txt');save(pg,'#evidence','reconciled.json')
j=json.loads((out/'reconciled.json').read_text());assert j['statement']==(out/'reconciled-final.txt').read_text()
person=next(x for x in j['contributors'] if x['id']=='LC-A')
assert person['replyVersion']==person['version']==ver and 'validation' in person['roles'] and j['order']=='role'
print('Two tabs 4/4 -> 3/4 -> 4/4; old',oldver,'latest',ver,'only resigned release; exact paired statement/evidence',len(j['contributors']))
assert json.loads((root/'project.json').read_text())['project_id']=='20261202-b9067e688427-P05'
print('Manifest ID matched')
