action=lambda a:pg.locator('[data-action="'+a+'"]:visible')
def load(path):action('manage').click();pg.locator('#import-file').set_input_files(path);action('restore').click()
def export(file):
 action('manage').click();save(pg,'[data-action=export]',file);action('close').click()
def amend(team,index,value):
 action('record').last.click();action('edit').click()
 pg.locator(f'.slot[data-team={team}][data-i="{index}"]').click();pg.locator('[data-action=replace][data-value='+value+']').click()
 pg.reload();assert '改判第 1' in txt(pg,'#editor-heading');action('review').click();return txt(pg,'#modal-body')
load(root/'demo/match.json');p=amend('A',0,'zero')
assert p.count('开投 A 队 → B 队')>=2 and '洞内 → 无分' in p and '9 ∶ 6' in p
pg.screenshot(path=out/'independent-preview.png');action('commit').click();assert txt(pg,'#total-a')=='9'
p=amend('A',0,'board');assert '无分 → 板上' in p;action('commit').click()
export('twice.json')
d=json.loads((out/'twice.json').read_text());assert len(d['game']['audit'])==2
for i,sides in enumerate([('hole','zero'),('zero','board')]):
 rec=d['game']['audit'][i];assert (rec['before']['A'][0],rec['after']['A'][0])==sides and rec['round']==1
load(out/'twice.json');pg.reload();assert (txt(pg,'#total-a'),txt(pg,'#total-b'))==('10','6')
action('manage').click();action('timeline').click();save(pg,'[data-action=report]','restored-report.txt')
report=(out/'restored-report.txt').read_text()
assert '洞内 → 无分' in report and '无分 → 板上' in report and '10 ∶ 6' in report
assert '开投 A 队 → B 队' in report and '开投 B 队 → A 队' in report
print('Round 1 game A bag 1 hole->zero->board; 12:6 -> 9:6 -> 10:6; two downstream openers retained in both directions; exported JSON, re-import, and new human-readable export agree.')
