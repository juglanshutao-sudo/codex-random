import os,json,subprocess,sys,tempfile
from pathlib import Path
src=Path(tempfile.mkdtemp())/'guard.pl'
src.write_text('''seed(a).
seed(a).
seed(b).
pair(X,box(X)).
guard(U,V,loop) :- pair(U,V), !.
guard(_,_,ok).
out(T) :- guard(node(X),X,Tag), seed(V), pack(Tag,V,T).
out(end).
pack(Tag,V,result(Tag,V)).
''')
proof=subprocess.check_output([sys.executable,'-B','cut_scope.py',str(src),'out(T)','--proofs','--json'],text=True)
events=json.loads(proof);answers=[e for e in events if e['kind']=='answer']
def clause(w):return int(w.split()[0].split('K')[1])
for a,chain in zip(answers,([7,6,1,9],[7,6,2,9],[7,6,3,9],[8]),strict=True):
 assert list(map(clause,a['proof']))==chain
assert [a['same_binding_as'] for a in answers]==[None,1,None,None]
assert not any(e['kind']=='cut' for e in events)
assert any(c['clause']==4 for e in events for c in e.get('occurs_check',[]))
got=[a['binding']['T'] for a in answers];assert got==['result(ok,a)','result(ok,a)','result(ok,b)','end']
swipl=os.environ.get('SWIPL','swipl')
for flag,tag in [('true','ok'),('false','loop')]:
 want='['+','.join([f'result({tag},a)',f'result({tag},a)',f'result({tag},b)','end'])+']'
 goal=f'set_prolog_flag(occurs_check,{flag}),findall(T,out(T),L),writeln(L),halt'
 out=subprocess.check_output([swipl,'-q','-f','none','-s',str(src),'-g',goal],text=True)
 assert out.strip()==want
 print('SWI',flag,out.strip())
print('proof clause paths, duplicate markers, indirect cycle, lack of cut, outer fallback matched')
