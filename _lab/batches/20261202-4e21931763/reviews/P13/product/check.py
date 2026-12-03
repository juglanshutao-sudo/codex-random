"""Exercise the published CLI on the committed example and independently authored wires."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
root=Path(sys.argv[1]).resolve()
def run(*args):
    p=subprocess.run([sys.executable,'-B',str(root/'duet.py'),*map(str,args)],
                     cwd=root,text=True,capture_output=True)
    return p.returncode,p.stdout,p.stderr
def put(path,item):path.write_text(json.dumps(item))
rules=root/'examples/arithmetic.rules.json'
net=root/'examples/join.net.json'
with tempfile.TemporaryDirectory() as folder:
    t=Path(folder)
    trace=t/'trace'; end=t/'net'
    code,out,err=run('run',rules,net,'--schedule','last','--save-net',end,'--trace',trace)
    assert code==0 and '@sum = 3' in out
    assert run('replay',trace)[0]==0
    assert json.loads(run('inspect',rules,end)[1])['outputs']['sum']==3
    print('Full run / reopen / independent normal form: 3.')
    tr=json.loads(trace.read_text());tr['events'][1]['pair'].reverse();put(trace,tr)
    assert run('replay',trace)[0]==2
    print('Changed event rejected.')
    # Reducing two disjoint unary Tie pairs simultaneously in either order produces
    # one new wire loop and a boundary-to-boundary wire, preserving three old loops.
    graft=t/'graft'; put(graft,dict(nodes={x:'Tie' for x in 'abcd'},free=['west','east'],
        loops=3,wires=[['a.0','b.0'],['c.0','d.0'],['a.1','b.1'],['@west','c.1'],['@east','d.1']]))
    for order in ('first','last'):
        assert run('run',root/'examples/splice.rules.json',graft,'--schedule',order,'--save-net',end)[0]==0
        g=json.loads(end.read_text()); assert g['loops']==4 and g['nodes']=={} and g['wires']==[['@east','@west']]
    print('Two independent local grafts: both orders yield four loops and intact named boundary.')
    same=t/'both'; p=run('run',rules,net,'--trace',same,'--save-net',same)
    print('Trace and network requested at same output:',p[0], 'replay exit',run('replay',same)[0])
    # Record a safe collision with only temporary input copies.
    inputcopy=t/'book'; inputcopy.write_bytes(rules.read_bytes()); orig=inputcopy.read_bytes()
    p=run('run',inputcopy,net,'--save-net',inputcopy)
    print('Output aliases source book:',p[0], 'book preserved',orig==inputcopy.read_bytes())
