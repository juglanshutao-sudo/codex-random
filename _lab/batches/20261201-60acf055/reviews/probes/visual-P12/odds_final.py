from pathlib import Path
from itertools import product
import sys,json,tempfile,subprocess
import fitz
root=Path(sys.argv[1]).resolve();out=Path(__file__).parent
shop=[('C',8,12,3,5),('D',10,16,8,11),('E',16,20,5,8),('F',20,26,4,7)]
def scenario(a,b,wait):
 # Fifth night, one die burned, stock after spoilage is 7 if waiting and 4 after C.
 sold=2 if wait else 3;receipts=10 if wait else 15;stock=7 if wait else 4
 nets=[receipts-2*(6-sold)]
 for burn,add in ((a,b),(b,a)):
  for code,lo,hi,cost,price in shop:
   if not wait and code=='C':continue
   if lo<=9+burn<=hi and stock+add>=cost:nets.append(receipts+price-2*(5-sold))
 return max(nets)
page=fitz.open(root/'print'/'rulebook.pdf')[2]
words=[w for w in page.get_text('words') if 70<w[0]<252 and 315<w[1]<500 and w[4] in ('9','22')]
assert len(words)==36
for j,((a,b),word) in enumerate(zip(product(range(1,7),repeat=2),sorted(words,key=lambda w:(round(w[1]),w[0])))):
 assert scenario(a,b,False)==int(word[4]) and scenario(a,b,True)==15
print('36 printed cells correct, taking C yields 9 in 9 cases, 22 in 27, wait all 15')
record=json.loads((root/'examples/loft-return.json').read_text())
with tempfile.TemporaryDirectory(dir=out) as tmp:
 path=Path(tmp)/'prefix.json';path.write_text(json.dumps(dict(shop=record['shop'],dice=record['dice'][:5],choices=record['choices'][:4])))
 for goal in ('coins','lease'):
  cmd=[sys.executable,'-B',str(root/'endgame.py')]
  a=subprocess.check_output(cmd+[str(path),'--night','5','--goal',goal],text=True)
  b=subprocess.check_output(cmd+[str(root/'examples/loft-return.json'),'--night','5','--goal',goal],text=True)
  assert a==b and '75/4' in a and '3/4' in a
  best=[l.strip() for l in a.splitlines() if l.endswith('*')];print(goal,best)
  assert len(best)==1 and best[0].split()[1]==('C' if goal=='coins' else '-')
 lines=['7 1']
 for i,(dice,action) in enumerate(zip(record['dice'],record['choices']),1):
  lines.append(' '.join(map(str,dice)))
  if i==5:lines.extend(['?','?租'])
  lines.append(' '.join(map(str,action)))
 saved=Path(tmp)/'table.json'
 table=subprocess.run([sys.executable,'-B',str(root/'wick.py'),'play','theatre','--table','--save',str(saved)],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True).stdout
 assert '请抄录两枚' in table and '75/4' in table and '净收 15' in table and json.loads(saved.read_text())==record
 print('Fair-die table entry, mistyped die, both live forecasts, saved decisions and 15 net agree')
