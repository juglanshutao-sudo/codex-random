from pathlib import Path
import re, sys, json, subprocess
import fitz
root=Path(sys.argv[1]).resolve(); work=Path(__file__).parent
def events(pdf):
 with fitz.open(pdf) as doc:
  assert len(doc)==1
  text=doc[0].get_text()
 events={}
 for m in re.finditer(r'^(\d{3})(?!\d)(.*?)(?=^\d{3}(?!\d)|^会合 |^第[一二三]场|\Z)',text,re.M|re.S):
  start=int(m[1]); item=' '.join(m[2].split())
  duration=re.search(r'(\d+)(?:\s*拍)?$',item)
  assert duration,(pdf,start,item)
  value=item[:duration.start()].strip()
  if value.endswith('休'): value='休'
  category=next((key for key in ['发令','听令','吸','齐','休'] if value.startswith(key)), '台词')
  value=''.join(value.split())
  assert start not in events
  events[start]=(int(duration[1]),category,value)
 return events
for variant in ('standard','variation'):
 folder=root/'edition'/variant
 tracks=[events(folder/(role+'.pdf')) for role in 'AB']
 for role,t in zip('AB',tracks):
  covered=[n for start,(duration,_,_) in t.items() for n in range(start,start+duration)]
  assert covered==list(range(1,125)),(role,covered)
 inter=(folder/'interleaved.txt').read_text()
 for b,(duration,kind,words) in tracks[0].items():
  if kind in ('发令','听令'):
   cb,kb,wb=tracks[1][b];assert kb!=kind and (cb,wb[2:])==(duration,words[2:])
   inhale=b+duration; sing=inhale+1
   assert tracks[0][inhale]==tracks[1][inhale] and tracks[0][inhale][:2]==(1,'吸')
   assert tracks[0][sing]==tracks[1][sing] and tracks[0][sing][1]=='齐'
   assert inter.count('齐读 '+tracks[0][sing][2][1:])==1
   print(variant,b,kind,words[2:],sing,tracks[0][sing][2][1:])
 # Confirm scene two/meeting four exchanges who begins; both variants rejoin at 79.
 source=1 if variant=='variation' else 0
 assert tracks[source][60][1]=='台词' and tracks[1-source][60][1]=='休'
 print('beats 60 and 79:',tracks[source][60],tracks[0][79])
 assert len(fitz.open(folder/'full.pdf'))==3
 # Regenerate chronological/text role representations and compare distributed files.
 for mode in ('A','B','interleaved','parallel','beats'):
  args=[sys.executable,'-B',str(root/'rehearsal.py'),'--read',mode]+(['--variant'] if variant=='variation' else [])
  assert subprocess.check_output(args)==(folder/(mode+'.txt')).read_bytes()
print('all ten text exports reproduced')
bad=json.loads((root/'score.json').read_text());bad['scenes'][2]['B'][1]['together']='我在这儿。'
dst=work/'bad.json';dst.write_text(json.dumps(bad,ensure_ascii=False))
badcase=subprocess.run([sys.executable,'-B',str(root/'rehearsal.py'),'--score',str(dst),'--read','B'],capture_output=True,text=True)
print('bad input:',badcase.returncode,badcase.stderr.strip());assert badcase.returncode and '第3场 第2段' in badcase.stderr and '文字冲突' in badcase.stderr
