"""Independent concrete oracle for V3's one-/two-lap and fixed-state queries."""
import json
from itertools import product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import subprocess

project=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(project))
from closure import analyze,path
from witness import diagnose

methods=list(product('R01n','R01nD'))
def leaf(c,dest):
    args={'0':[0],'1':[1],'n':['n'],'D':[{'pred':'n'}]}
    return {'return':'n'} if c=='R' else {'call':dest,'args':args[c]}
def func(choices,dest):
    return {'params':['n'],'body':{'if0':'n','zero':leaf(choices[0],dest),'positive':leaf(choices[1],dest)}}
def follow(entry,x,sites,ops):
    for site in sites:
        expected=entry+'.'+('z' if x==0 else 'p')
        if site!=expected:return None
        act=ops[entry][x!=0]
        if act=='R':return None
        x={'n':x,'D':x-1,'0':0,'1':1}[act]
        entry={'f':'g','g':'f'}[entry]
    return x

checks=0
for a,b in product(methods,repeat=2):
    source={'functions':{'f':func(a,'g'),'g':func(b,'f')}}
    cert=analyze(source,1024)
    for i,row in enumerate(cert['nodes']):
        if row['from']!=row['to']:continue
        sites=[rec['site'] for _,rec in path(cert,i)]
        result=diagnose(source,sites)
        args=range(2*len(sites)+4)  # Beyond this all 2L possible predecessor tests stay positive until a reset.
        entry=row['from']
        opts={'f':a,'g':b}
        for key,reps in [('one_lap',1),('two_laps',2)]:
            possible=any(follow(entry,x,sites*reps,opts) is not None for x in args)
            assert result[key]['feasible']==possible
            if possible:
                assert follow(entry,result[key]['example'][0],sites*reps,opts) is not None
        fixed=any(follow(entry,x,sites,opts)==x for x in args)
        witness=result['fixed_point']
        assert fixed==(witness is not None)
        if witness is not None:assert follow(entry,witness[0],sites,opts)==witness[0]
        checks+=1
print(checks,'typed self-loop paths: one-lap, two-lap and one-lap fixed-state answers matched independent concrete source evaluation.')

def cmd(tool,*args,code=0):
    proc=subprocess.run([sys.executable,'-B',str(project/tool),*map(str,args)],capture_output=True,text=True)
    assert proc.returncode==code,(proc.returncode,proc.stdout,proc.stderr)
    return proc.stdout
with TemporaryDirectory() as temp:
    temp=Path(temp)
    ex=project/'examples';ev=project/'evidence'
    for name in ['reset.v1.cert.json','reset.cert.json']:
        print(cmd('replay.py',ex/'reset.json',ev/name).strip())
    for name in ['lost','repeat']:
        data=json.loads(cmd('seal.py','probe',ex/(name+'.json'),ev/(name+'.cert.json'),'--json'))
        print(name,data['path'],data['one_lap'],data['two_laps'],data['fixed_point'])
    cert=temp/'relay'
    cmd('seal.py','check',ex/'relay.json','--save',cert)
    doc=json.loads(cert.read_text()); doc['nodes'][0]['matrix'][0]='=='
    cert.write_text(json.dumps(doc))
    cmd('seal.py','probe',ex/'relay.json',cert,'--node',2,code=2)
    cmd('seal.py','check',ex/'relay.json','--budget',2,'--save',cert,code=3)
    cmd('replay.py',ex/'relay.json',cert,code=2)
    print('A changed direct matrix was rejected by probe; a budget-limited report could not stand in for a certificate.')
