from pathlib import Path
import subprocess, sys, json
d=Path.cwd()
root=next(d.glob('*p13'))
p=d/'p13-v3.assembly'
p.write_text('READ\nSTORE value\nREAD\nSTORE value\nLOAD value\nEMIT\nPUSH 0\nEMIT\nHALT\nother: PUSH 99\nHALT\n')
def cli(cmd):
    q=subprocess.run([sys.executable,'-B',root/'unspool.py',p,'--input','0','--input','-7'],input=cmd,text=True,capture_output=True)
    rows = [json.loads(x) for x in q.stdout.splitlines()]
    return q.returncode, rows
commands=['run','state','back','replay','rewind emit','rewind emit','rewind store value','rewind read','rewind store value','rewind read','replay 9']
code,rs=cli('\n'.join(commands))
assert code==0
assert [x['position'] for x in rs]==[9,9,8,9,7,5,3,2,1,0,9]
assert all('next' not in rs[i] for i in (0,1,3,10))
assert rs[2]['next']['source']=='HALT'
assert rs[0]['state']==rs[3]['state']==rs[-1]['state']
assert all(x['recorded']==9 for x in rs)
assert rs[4]['state']['output']==[-7] and rs[4]['state']['stack']==[0]
assert rs[6]['state']['memory']=={'value':0} and rs[6]['state']['stack']==[-7]
assert rs[8]['state']['memory']=={} and rs[8]['state']['stack']==[0]
print('successful positions:',[x['position'] for x in rs], 'named events:',[x['matched']['step'] for x in rs if 'matched' in x], 'final state',rs[-1]['state'])
for req in ['rewind emit','rewind store Value','rewind store','rewind store 4','rewind read argument']:
    code,rows=cli('run\nrewind store value\n'+req)
    assert code==2 and all(rows[-2][k]==rows[-1][k] for k in ['position','recorded','state','next'])
    print('unchanged after:',req,'history',rows[-1]['recorded'],'position',rows[-1]['position'])
