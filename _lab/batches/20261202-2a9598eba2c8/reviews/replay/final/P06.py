from pathlib import Path
import re,subprocess,tempfile,shutil,hashlib
def run(*args,code=0):
 p=subprocess.run(['python','-ISB','ripples.py',*map(str,args)],capture_output=True,text=True,timeout=8)
 assert p.returncode==code,(args,p.stderr);return p.stdout if code==0 else p.stderr
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);old=p/'old';new=p/'new'
 for d in [old,new]:
  (d/'locale').mkdir(parents=True);(d/'other.ftl').write_text('good = Other\n')
 bad='locale/menu-comments.ftl'
 for bt in [b'field = '+b'\xff','\ufefffield = 猫'.encode()+b'\xff']:
  for who,side in [(old,'old'),(new,'new')]:
   (who/bad).write_bytes(bt);out=run('compare',old,new,code=2)
   assert side in out and bad in out and f'byte {len(bt)-1} ' in out
   print(out.strip());(who/bad).unlink()
 # A depth-19 multigraph where every level has ten concrete source locations to the preceding level.
 for d,term in [(old,'Before'),(new,'After')]:
  lines=['-term = '+term];prev='-term'
  for i in range(1,20):
   lines.append(f'row{i} = '+' / '.join(['{ '+prev+' }']*10)); prev='row'+str(i)
  (d/'routes.ftl').write_text('\n'.join(lines)+'\n')
 save=p/'bundle.json'
 run('compare',old,new,'--side','new','--message','row1','--save',save)
 shutil.rmtree(old);shutil.rmtree(new)
 for depth,total in [(1,'10'),(18,str(10**18)),(19,'>'+str(10**18))]:
  answers=[]
  for k in [1,3,50]:
   txt=run('show',save,'--side','new','--source=-term','--message','row'+str(depth),'--paths',k)
   chains=[l.strip() for l in txt.splitlines() if l.lstrip().startswith('#')]
   count=min(k,10**depth)
   assert f'{total} shortest site path(s) | showing {count}' in txt
   assert len(chains)==len(set(chains))==count and all(x.count('-->')==depth for x in chains)
   if answers:assert chains[:len(answers)]==answers
   answers=chains
   print('depth',depth,'expected',total,'K',k,'emitted',len(chains))
 for k in [0,51]:
  assert '1 to 50' in run('show',save,'--paths',k,code=2)
# Independent local source-position oracle for the real three-file excerpt.
r=subprocess.check_output(['python','-ISB','evidence/firefox_probe.py'],text=True)
assert r==Path('evidence/firefox-paths.txt').read_text()
references=re.findall(r'@ (\w+\.ftl):(\d+):(\d+)\]--> -brand-short-name',r)
assert len(references)==len(set(references))==7
for file,line,col in references:
 path=Path('examples/firefox')/file
 s=path.read_text().splitlines()[int(line)-1]
 assert s[int(col)-1:].startswith('-brand-short-name')
print('Mozilla excerpt seven independently positioned refs',references)
