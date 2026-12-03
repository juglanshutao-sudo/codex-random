action=lambda a:pg.locator('[data-action="'+a+'"]:visible')
def pick(t,v):pg.locator('[data-action=pick][data-team='+t+'][data-value='+v+']').click()
def finish():action('review').click();log('Adjudication',txt(pg,'#modal-body'));action('commit').click()
def backup(filename):action('manage').click();save(pg,'[data-action=export]',filename);action('close').click()
def load(path):action('manage').click();pg.locator('#import-file').set_input_files(path);action('restore').click()
assert action('review').is_disabled()
for t,bags in [('A',['hole','board','board','zero']),('B',['board','board','zero','zero'])]:
 for b in bags:pick(t,b)
finish()
assert txt(pg,'#total-a')=='3';assert txt(pg,'#opening')=='A 队开投'
for t in 'AB':
 for _ in range(4):pick(t,'board')
finish()
assert txt(pg,'#total-a')=='3';assert txt(pg,'#opening')=='A 队开投'
load(root/'demo/match.json')
assert txt(pg,'#total-a')=='12' and txt(pg,'#total-b')=='6'
assert pg.locator('.slot.filled').count()==6
pg.reload();assert pg.locator('.slot.filled').count()==6
backup('before-correction.json')
action('record').last.click();action('edit').click()
pg.locator('.slot[data-team=A][data-i="0"]').click();pg.locator('[data-action=replace][data-value=zero]').click()
pg.reload();assert '改判第 1' in txt(pg,'#editor-heading');finish()
backup('after-correction.json')
a=json.loads((out/'after-correction.json').read_text());assert a['game']['rounds'][0]['A'][0]=='zero' and a['game']['rounds'][0]['edits']==1
assert len(a['draft']['A'])==3 and len(a['draft']['B'])==3
action('record').last.click();log('Reopened correction receipt',txt(pg,'#modal-body'));pg.screenshot(path=out/'amended-receipt.png');action('close').click()
log('Persisted amended round',a['game']['rounds'][0]);assert set(a['game']['rounds'][0])=={'A','B','edits'}
action('manage').click();pg.locator('#import-file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'});pg.get_by_text('无法导入备份',exact=True).wait_for();action('close').click()
load(out/'after-correction.json');pg.reload();assert txt(pg,'#total-a')=='9' and txt(pg,'#total-b')=='6'
log('Restored corrected match',txt(pg,'#total-a'),txt(pg,'#total-b'),txt(pg,'#opening'))
