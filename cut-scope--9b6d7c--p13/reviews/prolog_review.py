from pathlib import Path
import json,sys,subprocess,os,tempfile
swipl=os.environ.get('SWIPL','swipl')
def run(query, *opts, code=0, input=''):
 p=subprocess.run([sys.executable,'-B','cut_scope.py',str(src),query,*opts],input=input,capture_output=True,text=True)
 assert p.returncode==code, (p.stderr,p.returncode)
 return p.stdout
source='''shade(a). shade(b). shade(b).
m(X,Y) :- shade(X), !, shade(Y).
m(z,z).
out(X,Y) :- m(X,Y).
out(c,c).
'''
with tempfile.TemporaryDirectory() as temp:
 src=Path(temp)/'pairs.pl';src.write_text(source)
 for goal,expected in [('out(X,Y)',['a-a','a-b','a-b','c-c']),('out(X,Y),shade(Y)',['a-a','a-b','a-b','a-b','a-b']),('out(X,Y),!',['a-a'])]:
  result=run(goal,'--json')
  out=Path(temp)/'trace.json';out.write_text(result);ev=json.loads(out.read_text())
  ans=[a['binding']['X']+'-'+a['binding']['Y'] for a in ev if a['kind']=='answer']
  assert ans==expected
  # Write terms rather than converting compound X-Y to an atom.
  sw=subprocess.check_output([swipl,'-q','-f','none','-s',str(src),'-g',f"findall(X-Y,({goal}),L),writeln(L),halt"],text=True)
  assert sw.strip().strip('[]').split(',')==ans
  print(goal,ans,ev[-1]['status'])
 x=run('out(X,Y)','--next',input='\nq\n');assert x.count('答案')==2 and 'stopped' in x
 assert 'truncated' in run('out(X,Y)','--limit','1',code=3)
 assert run('unknown(X)','--json',code=2)==''
 print('next, quit, budget, undefined: pass')
