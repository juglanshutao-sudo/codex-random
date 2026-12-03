"""Run from the frozen Frame Duet root, with standard-library Python."""
from pathlib import Path
from subprocess import run, Popen, PIPE
import json, select, struct, sys, tempfile
def cli(*args, data=None, rc=0):
    result = run([sys.executable, 'duet.py', *args], input=data, capture_output=True)
    assert result.returncode == rc, result
    return result
def compare(a, b, abc, *extra, rc=0):
    args=['compare','examples/compare/'+a+'.json','examples/compare/'+b+'.json','--alphabet',abc,'--max-bytes','2']
    return json.loads(cli(*args,*extra,rc=rc).stdout)
out={}
for a,b,abc,code,bounds in [('old-wide','new-narrow','00','frame-count',[(0,1),(1,2)]),('old-pair','new-partial','0001','truncated',[(0,1)]),('old-pair','new-tag','0001','unknown-tag',[(0,1)])]:
    r=compare(a,b,abc); new=r['new']; fs=[(x['start'],x['end']) for x in new['frames']]
    assert fs==bounds and new['error']['code']==code and (r['old']['frame']['start'],r['old']['frame']['end'])==(0,2)
    out[b]={'hex':r['hex'],'tested':r['tested'],'frames':new['frames'],'error':new['error']}
budget=compare('old-wide','new-narrow','00','--budget','2',rc=2)
assert budget['next_hex']=='0000';out['budget']=budget
with Popen([sys.executable,'duet.py','inspect','examples/score-v1.json','-','--jsonl','--chunk','200'],stdin=PIPE,stdout=PIPE,stderr=PIPE) as p:
    p.stdin.write(bytes.fromhex('00af'));p.stdin.flush()
    assert select.select([p.stdout],[],[],3)[0] and p.poll() is None
    first=json.loads(p.stdout.readline()); assert first['value']['vendor']=='af'
    p.stdin.write(bytes.fromhex('00feff')); p.stdin.close()
    second=json.loads(p.stdout.readline()); err=json.loads(p.stderr.read()); assert p.wait()==1
    assert second['start']==2 and second['end']==4 and err['offset']==5
    out['live_then_error']={'before_eof':first,'same_block_prefix':second,'error':err,'exit':1}
with tempfile.TemporaryDirectory() as root:
    dest=Path(root)/'write.phdr'; raw=Path('data/presets.phdr').read_bytes(); sch='examples/sf2-phdr.json'
    vals=cli('inspect',sch,'-','--jsonl','--values','--chunk','5',data=raw).stdout
    rows=list(map(json.loads,vals.splitlines())); independent=list(struct.iter_unpack('<20sHHHIII',raw))
    assert len(rows)==len(independent)==8 and all([u[0].hex(),*u[1:]]==list(r.values()) for u,r in zip(independent,rows))
    cli('encode',sch,'-',str(dest),'--jsonl',data=vals)
    assert raw==dest.read_bytes() and vals==cli('inspect',sch,str(dest),'--jsonl','--values','--chunk','1').stdout
    bad=cli('encode',sch,'-',str(dest),'--jsonl',data=vals+b'{}\n',rc=1)
    assert dest.read_bytes()==raw and len(list(Path(root).iterdir()))==1
    out['reopen']={'rows':8,'bytes':len(raw),'all_fields_struct_checked':True,'failed_write_preserved':True,'error':json.loads(bad.stderr)}
print(json.dumps(out,indent=2))
