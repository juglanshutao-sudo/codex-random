from pathlib import Path
from functools import partial
from itertools import permutations,product,combinations
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import json,sys,re
out=Path(__file__).parent
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
wards=('Quay','Bank','Rise');works=('Ferry','Lamps','Crane')
pairs=list(combinations(range(3),2));assignments=list(permutations(range(3)))
def agree(world,d):
 ranks=[ranking.index(w) for ranking,w in zip(world,d)]
 return max(ranks)<2 and ranks.count(0)>=2
worlds=[w for w in product(assignments,repeat=3) if any(agree(w,d) for d in assignments)]
def votes(w,q):
 a,b=pairs[q%3]
 return sum(w[i].index(a)<w[i].index(b) for i in pairs[q//3])
def parse_clues(p):
 log=[]
 for row in p.locator('.log li:has(b)').all():
  a,b=row.locator('b').text_content().split(' · ')
  q=3*pairs.index(tuple(wards.index(x) for x in a.split(' & ')))+pairs.index(tuple(works.index(x) for x in b.split(' / ')))
  log.append((q,int(row.locator('small').text_content()[0])))
 return log
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1])) as srv,sync_playwright() as pw:
 Thread(target=srv.serve_forever,daemon=True).start()
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 report={}
 for touch in (False,True):
  mode='touch' if touch else 'keyboard';seed=3 if touch else 1
  ctx=b.new_context(viewport={'width':320 if touch else 1280,'height':568 if touch else 800},is_mobile=touch,has_touch=touch)
  p=ctx.new_page();p.goto('http://127.0.0.1:'+str(srv.server_port)+'/?folio='+str(seed))
  def action(loc):
   if touch:loc.tap()
   else:loc.focus();p.keyboard.press('Enter')
  def act(sel):action(p.locator(sel))
  def budget():return int(p.locator('.budget').inner_text().split()[0])
  def focus():return p.evaluate('document.activeElement.id')
  def total():return p.locator('#case-count').text_content()
  act('#nav-evidence');clues=parse_clues(p)
  pool=[w for w in worlds if all(votes(w,q)==v for q,v in clues)]
  ranked=sorted([(sum(agree(w,d) for w in pool),d) for d in assignments], key=lambda z:(min(z[0],len(pool)-z[0]),z[1]), reverse=True)
  count,d=ranked[0];assert 0<count<len(pool)
  act('#nav-draft')
  for i,value in enumerate(d):p.locator('#ward-'+str(i)).select_option(str(value))
  act('#audit-draft');assert focus()=='case-title' and total().startswith(f'{count} of {len(pool)} profiles')
  counters=[w for w in pool if not agree(w,d)]
  if len(counters)>1:
   ix=p.locator('#counter-index');ix.focus()
   if touch:ix.select_option(str(len(counters)-1))
   else:p.keyboard.press('End')
  witness=tuple(tuple(works.index(w) for w in rank.split(' › ')) for rank in p.locator('.witness li span').all_text_contents())
  assert witness in counters and all(votes(witness,q)==v for q,v in clues)
  ranks=[r.index(x)+1 for r,x in zip(witness,d)]
  assert all(f'ranks {n} of 3' in s for s,n in zip(p.locator('.witness small').all_text_contents(),ranks))
  action(p.get_by_text('Check this example against the minutes',exact=True))
  for row,(q,v) in zip(p.locator('.receipts li').all_text_contents(),clues,strict=True):assert f'Example {v}–{2-v} · recorded {v}–{2-v}' in row
  free=[q for q in range(9) if q not in dict(clues)];pred=[]
  for q in free:
   p.locator('#rehearsal').select_option(str(q))
   action(p.get_by_text('Read the supporting example',exact=True))
   desc=p.locator('.rehearse details p').text_content().strip('.')
   support=tuple(tuple(works.index(y) for y in v.split(': ')[1].split(' › ')) for v in desc.split('. '))
   assert support in pool and agree(support,d)
   a=votes(witness,q);g=votes(support,q)
   assert p.locator('#rehearsal-result').text_content().startswith(f'Counterexample {a}–{2-a} · Supporting example {g}–{2-g}')
   pred.append((q,a,g))
  # Select a separating comparison at the end of the available list when possible.
  q,a,g=next(z for z in reversed(pred) if z[1]!=z[2])
  p.locator('#rehearsal').select_option(str(q))
  before=budget()
  p.locator('.rehearse').scroll_into_view_if_needed()
  p.screenshot(path=str(out/(mode+'-forecast.png')))
  act('#prepare-motion')
  assert budget()==before and focus()=='ask'
  assert p.locator(f'#pick-0-{q//3}').get_attribute('aria-pressed')=='true' and p.locator(f'#pick-1-{q%3}').get_attribute('aria-pressed')=='true'
  act('#ask');assert budget()==before-1 and p.locator('#ask').is_disabled()
  n=int(p.locator('.tallies b').first.text_content());reduced=[w for w in pool if votes(w,q)==n]
  act('#nav-evidence');act('#audit-open');assert total().startswith(f'{sum(agree(w,d) for w in reduced)} of {len(reduced)} profiles')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  report[mode]={'seed':seed,'allocation':d,'initialWorlds':len(pool),'support':count,'witness':witness,'clues':clues,'predictions':pred,'preparedAndPaid':q,'observed':n,'reducedWorlds':len(reduced),'updatedSupport':sum(agree(w,d) for w in reduced),'budgetBefore':before,'budgetAfter':budget()}
  ctx.close()
 b.close()
(out/'challenge-probe.json').write_text(json.dumps(report,indent=2)+'\n')
