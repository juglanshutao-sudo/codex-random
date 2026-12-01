from pathlib import Path
import subprocess, tempfile, json, sys, os, csv, itertools
from collections import Counter
from fractions import Fraction
import fitz
ROOT=Path(sys.argv[1])
def write(path,data): path.write_text(json.dumps(data));return path
def cmd(*args,code):
 r=subprocess.run([sys.executable,str(ROOT/'press.py'),*map(str,args)],text=True,capture_output=True,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
 assert r.returncode==code,(r.returncode,code,r.stdout,r.stderr)
 return r.stdout.strip().splitlines()
def rows(path):return list(csv.DictReader(path.open()))
def oracle(a,b):
 diffs=Counter((x>y)-(x<y) for x,y in itertools.product(a,b))
 return (diffs[1],diffs[0],diffs[-1])
def inspect(kit):
 doc=json.loads((kit/'design.json').read_text());faces=doc['faces'];spec=doc['spec']
 mat=rows(kit/'matrix.csv'); assert len(mat)==len(faces)**2
 for row in mat:
  a,b=faces[row['left']],faces[row['right']];w,t,l=oracle(a,b)
  assert (int(row["wins"]),int(row["ties"]),int(row["losses"]))==(w,t,l)
  assert Fraction(row["raw_win"])==Fraction(w,len(a)*len(b))
  assert row["decisive_win"]==(str(Fraction(w,w+l)) if w+l else '')
 allw=rows(kit/'witness.csv');seen=set()
 for row in allw:
  a,b,i,j=row['left'],row['right'],int(row['left_face'])-1,int(row['right_face'])-1
  x,y=faces[a][i],faces[b][j];assert [int(row['left_value']),int(row['right_value'])]==[x,y]
  assert row['outcome']==("win" if x>y else "tie" if x==y else "loss")
  seen.add((a,b,i,j))
 assert len(seen)==len(allw)==sum(map(len,faces.values()))**2
 assert Counter(itertools.chain.from_iterable(faces.values()))==Counter(spec['inventory'])
 return doc
with tempfile.TemporaryDirectory() as folder:
 out=Path(folder)
 print(cmd('solve',ROOT/'examples/three-cubes.json',out/'a','--budget','100000',code=0))
 original=inspect(out/'a')
 assert original==json.loads((ROOT/'proof/table-kit/design.json').read_text())
 cmd('open',out/'a/design.json',out/'b',code=0)
 assert (out/'a/table-kit.pdf').read_bytes()==(out/'b/table-kit.pdf').read_bytes()
 base=original['faces'];edges=original['spec']['edges']
 def score(f):
  odds=[Fraction(oracle(f[a],f[b])[0],len(f[a])*len(f[b])) for a,b in edges]
  return sum(v>Fraction(1,2) for v in odds),tuple(sorted(odds))
 trials=[]
 for a,b in itertools.combinations(base,2):
  for i,j in itertools.product(range(6),repeat=2):
   trial={k:v.copy() for k,v in base.items()};trial[a][i],trial[b][j]=trial[b][j],trial[a][i]
   trials.append((score(trial),trial))
 print(cmd('tune',out/'a/design.json',out/'tune',code=0))
 actual=inspect(out/'tune');assert score(actual['faces'])==max(score(base),max(t[0] for t in trials))
 poor=min(trials,key=lambda x:x[0])[1]
 cmd('open',write(out/'edited.json',{**original,'faces':poor}),out/'edited',code=5)
 assert inspect(out/'edited')['faces']==poor
 cmd('open',out/'edited/design.json',out/'edited2',code=5)
 assert (out/'edited/table-kit.pdf').read_bytes()==(out/'edited2/table-kit.pdf').read_bytes()
 broken={k:v.copy() for k,v in poor.items()};broken['Tide'][1]=908
 cmd('open',write(out/'invalid.json',{**original,'faces':broken}),out/'invalid',code=2);assert not (out/'invalid').exists()
 cmd('solve',ROOT/'examples/three-cubes.json',out/'partial','--budget','1',code=3)
 cmd('solve',ROOT/'examples/no-cycle.json',out/'no',code=4)
 doc=fitz.open(out/'a/table-kit.pdf')
 assert len(doc)==3
 for page in doc:
  assert abs(page.rect.width*25.4/72-210)<.002 and abs(page.rect.height*25.4/72-297)<.002
  for word in page.get_text('words'):assert page.rect.contains(fitz.Rect(word[:4]))
  line=[d for d in page.get_drawings() if len(d['items'])==1 and abs(d['rect'].width*25.4/72-50)<.001]
  assert len(line)==1
 doc.close()
 print('PASS 324 physical pairs, 9 matrix rows, all 108 position swaps, lower-quality edit and reopen, corrupt / budget / impossible, A4 and printed 50 mm on all pages')
 edge={'sizes':{'label':2,'available':2},'inventory':[-2,-2,3,3],'edges':[['available','label']],'rule':'majority'}
 print(cmd('solve',write(out/'header.json',edge),out/'edge',code=0))
 hdr=(out/'edge/inventory.csv').read_text().splitlines()
 print('inventory.csv collision:',hdr)
 print('DictReader:',rows(out/'edge/inventory.csv'))
