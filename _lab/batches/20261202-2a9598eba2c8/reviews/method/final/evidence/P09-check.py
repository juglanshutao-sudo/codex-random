"""Fresh two-reservoir solve, changed resistance, independent reopen, reordered exported rows and deliberate direction/flow changes."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

def cli(program,*args,expected=0):
    r=subprocess.run([sys.executable,program,*map(str,args)],capture_output=True,text=True)
    assert r.returncode==expected,(r.stdout,r.stderr)
    return r.stdout
with TemporaryDirectory() as tmp:
    root=Path(tmp);model=root/'m.json';modified=root/'m2.json';sol=root/'s.json';sol2=root/'s2.json';audit=root/'a.json'
    m={"nodes":[{"id":"e","head":19},{"id":"w","head":10}],"edges":[{"id":"r","from":"w","to":"e","r":1}]}
    model.write_text(json.dumps(m));cli('loop_head.py',model,'--json',sol)
    m["nodes"].reverse(); m["edges"][0]["r"]=9;modified.write_text(json.dumps(m));cli('loop_head.py',modified,'--json',sol2)
    doc=json.loads(sol.read_text());doc['components'][0]['nodes'].reverse();sol.write_text(json.dumps(doc))
    cli('check_result.py',model,sol,'--json',audit)
    assert json.loads(audit.read_text())["passed"]
    text=cli('compare.py',model,sol,modified,sol2)
    assert next(s.split() for s in text.splitlines() if s.startswith('r '))==['r','flow_L_s','-3','-1','+2','L/s']
    print(text.strip())
    edge=doc['components'][0]['edges'][0];edge['flow_L_s']=3
    sol.write_text(json.dumps(doc));cli('check_result.py',model,sol,'--json',audit,expected=2)
    failed=[x for x in json.loads(audit.read_text())['checks'] if not x['passed']]
    print('wrong flow',failed);assert any(x['kind']=='pipe' and x['residual']==-18 for x in failed)
    cli('compare.py',model,sol,modified,sol2,expected=1)
