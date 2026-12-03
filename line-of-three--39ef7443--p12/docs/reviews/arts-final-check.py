from pathlib import Path
import xml.etree.ElementTree as E
import subprocess,json,math
N='{http://www.w3.org/2000/svg}'
def call(*args,code=0):
 r=subprocess.run(['python','press.py',*map(str,args)],capture_output=True,text=True)
 assert r.returncode==code,(r.returncode,r.stderr,args)
 return json.loads(r.stdout) if code==0 else r.stderr.strip()
call('build','examples/ink.json','/tmp/arts-f12-ink')
call('build','docs/reviews/arts-offset-v1.json','/tmp/arts-f12-offset')
ink=Path('/tmp/arts-f12-ink/plate.svg')
def mutation(name,fn):
 t=E.parse(ink); g=t.find(f".//{N}g[@id='ruler-C']");fn(g); p=Path('/tmp/arts-f12-'+name+'.svg');t.write(p);return p
bad=mutation('hidden',lambda g:g.set('display','none'))
print('hidden C',call('read',bad,4,5,code=2))
unknown=mutation('fade',lambda g:g.find(N+'text').set('fill-opacity','.5'))
print('transparent C numeral',call('read',unknown,4,5,code=2))
data=call('budget',ink,80,150,1,'/tmp/arts-f12-budget')
def major_positions(g):
 kids=list(g); return {float(kids[i+1].text):float(k.get('y1')) for i,k in enumerate(kids) if k.get('data-labeled')=='1'}
c=E.parse(ink).find(f".//{N}g[@id='ruler-C']")
pos=major_positions(c);mmperlog=abs(pos[200]-pos[2])/math.log(100)
for displacement in (data['allowed_middle_mm'],data['declared_middle_mm']):
 errors=[abs(v*math.exp(sign*displacement/mmperlog)-v) for v in range(80,151) for sign in (-1,1)]
 print('sampled integers 80..150, both signs; displacement',displacement,'max error',max(errors))
 assert (max(errors)<=1)==(displacement==data['allowed_middle_mm'])
end=call('budget',ink,2,80,1,'/tmp/arts-f12-end')
assert end['allowed_middle_mm']==0
print('touch lower endpoint',end['allowed_middle_mm'])
proof=Path('/tmp/arts-f12-offset/proof.md').read_text()
for s in ['1000000.1 | 0.25 | 1000000.35','1000000.4 | 0.25 | 1000000.65']: assert s in proof;print('proof',s)
# Inkscape permits selecting two printed numeral objects and swapping their positions,
# leaving their XML order unchanged. Does the reader measure the actual proximity?
def swap(g):
 labels={n.text:n for n in g.findall(N+'text')}
 a,b=labels['20'],labels['30']; ay,by=a.get('y'),b.get('y');a.set('y',by);b.set('y',ay)
mistag=mutation('swapped-labels',swap)
print('swapped printed positions 20 and 30, recovered',call('read',mistag,4,5)['read'])

print('swapped labels accepted by budget',call('budget',mistag,15,32,1,'/tmp/arts-f12-mistagbudget')['certified'])
