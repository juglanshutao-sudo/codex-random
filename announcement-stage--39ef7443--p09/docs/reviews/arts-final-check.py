from pathlib import Path
import json,subprocess,itertools
def run(cmd,*a,rc=0,raw=False):
 r=subprocess.run(['python','stage.py',cmd,*map(str,a)]+([] if raw else ['--json']),text=True,capture_output=True)
 assert r.returncode==rc,(r.stderr,r.returncode)
 return r.stdout if raw else json.loads(r.stdout)
text=run('run','examples/curtain-apart.json',rc=1,raw=True)
failure=text.split('[reply]')[-1]
print('DEFAULT STOP',failure.strip());assert '每个世界中 亮 都为真' in failure and '递信人' in failure
base=run('run','examples/night-watch.json','--omit','s2-1','--omit','bell')
path=Path('/tmp/arts09-restored.json')
path.write_text(json.dumps(base['source']))
again=run('run',path,*[k for id in base['omitted'] for k in ('--omit',id)])
assert again==base and all('says' in cue for r in base['rounds'] for cue in r['lines'])
print('Round-trip independent JSON',again==base,'ordered omissions',base['omitted'])
cut=run('cut','examples/bell-signoff.json')
print('bell',cut['omitted'],cut['timeline'][-1]);assert cut['omitted']==['east','repeat-east','sign']
assert run('cut','examples/bell-signoff.json','--keep','sign')['status']=='impossible'
# Goal starts true, falls after q, then rises after p. Duplicate p in a separate
# round; removing either copy leaves the other intact.
worlds=[dict(id=str(i)+str(j),true=[f for f,v in zip(('p','q'),(i,j)) if v],see={'s':'screen'}) for i,j in itertools.product((0,1),repeat=2)]
ids=['q1','p1','p2'];form=['q','p','p']
script=dict(title='Independent overlap',facts=['p','q'],agents=['s'],actual='11',worlds=worlds,goal=['or',['K','s','p'],['not',['K','s','q']]],rounds=[dict(name=key,lines=[dict(id=key,text=key,says=f)]) for key,f in zip(ids,form)])
path.write_text(json.dumps(script))
out=run('cut',path)
assert out['omitted']==['p1','p2'] and [s['edited_goal'] for s in out['timeline']]==[True,False,False,False]
assert run('cut',path,'--keep','p1')['status']=='impossible'
assert run('cut',path,'--budget',1)['status']=='budget'
print('Custom four-world minimum',out['omitted'],'base timeline',[s['original_goal'] for s in out['timeline']],'edited',[s['edited_goal'] for s in out['timeline']],'terminal worlds',out['timeline'][-1]['edited_worlds'])
print('keep p1 -> impossible; budget 1 -> budget')
