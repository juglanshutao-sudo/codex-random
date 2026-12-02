from pathlib import Path
import sys,json,itertools,re,threading,functools
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
# The concluded 7/17 game entered through the six-round UI in table_probe.py.
game=json.loads((Path(__file__).parent/'game.json').read_text());assert len(game['rounds'])==6
def simulate(moves):
 seal=game['seal'];score={'A':0,'B':0};rack=None;wins=[];seals=[]
 for value,move in zip(game['order'],moves):
  a,b,act=move['a'],move['b'],move['action'];w='A' if a>b else 'B' if b>a else seal
  wins.append(w); opp=lambda p:'B' if p=='A' else 'A'
  if a==b:seal=opp(seal)
  seals.append(seal)
  if rack:
   old,guess,amount=rack;recipient=old if guess==w else opp(old);score[recipient]+=amount*(2 if guess==w else 1);rack=None
  if act=='bank':score[w]+=value
  else:rack=(w,act,value)
 return score,wins,seals
moves=game['rounds'];orig,wins,seals=simulate(moves)
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':390,'height':900});page.goto(f'http://127.0.0.1:{server.server_port}')
 page.locator('#import').set_input_files(Path(__file__).parent/'game.json')
 page.locator('#analysisRound').wait_for();assert len(page.locator('#analysisRound option').all())==5
 for n in range(1,6):
  page.locator('#analysisRound').select_option(str(n));k=page.locator('#known').inner_text()
  pa=set(range(1,7))-{m['a'] for m in moves[:n]};pb=set(range(1,7))-{m['b'] for m in moves[:n]}
  a_wins=sum(a>b or a==b and seals[n-1]=='A' for a,b in itertools.product(pa,pb))
  assert f'A 胜 {a_wins} 组，B 胜 {(6-n)**2-a_wins} 组' in k
  for col,act in zip(page.locator('#alternatives > div').all(),['bank','A','B']):
   test=[dict(m) for m in moves]; test[n-1]['action']=act; s,_,_=simulate(test)
   scores=col.locator('strong').inner_text().split(' ∶ '); assert list(map(int,scores))==[s['A'],s['B']]
   margin=(s['A']-s['B']-orig['A']+orig['B'])*(1 if wins[n-1]=='A' else -1)
   assert int(col.locator('span').inner_text().split()[-1])==margin
  print('round',n,'pairs',a_wins,(6-n)**2-a_wins,'3 score and signed margin comparisons pass')
 browser.close()
