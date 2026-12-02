"""Run with python probe.py /path/to/project."""
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
from folio import Replica

seed = Replica('ship','seed')
seed.insert(0, '⚓a')
left, right = seed.fork('port'), seed.fork('star')
left.delete(1)
right.insert(2,'潮')
packets = [seed.export(), left.export(seed.receipt()), right.export(seed.receipt())]
for seq in permutations(packets):
    peer = Replica('ship','read')
    for packet in (*seq, seq[0]):
        peer.receive(packet)
        peer = Replica.restore(json.loads(json.dumps(peer.snapshot())))
    assert peer.text == '⚓潮' and not peer.pending()
print('6 delivery orders with duplicate and reopen:',peer.text)

with tempfile.TemporaryDirectory() as folder:
    p = Path(folder)
    def run(*args):
        return subprocess.run([sys.executable, '-m','folio', *map(str,args)], cwd=root,
                              text=True,capture_output=True)
    assert run('new',p/'seed','--actor','source','--doc','document','--text','S').returncode==0
    for key, char in [('x','X'),('y','Y')]:
        assert run('fork',p/'seed',p/key,'--actor','writer').returncode==0
        assert run('insert',p/key,1,char).returncode==0
        (p/(key+'.vec')).write_text(run('vector',p/key).stdout)
    for src,dst in [('x','y'),('y','x')]:
        delta = run('export',p/src,'--since',p/(dst+'.vec'))
        print('delta', src, dst, delta.returncode, delta.stderr.strip())
        if delta.returncode == 0:
            (p/(src+'.delta')).write_text(delta.stdout)
            print('ops',len(json.loads(delta.stdout).get('ops',[])),'import',
                  run('import',p/dst,p/(src+'.delta')).returncode)
    print('post-exchange texts', run('text',p/'x').stdout, run('text',p/'y').stdout)
    (p/'full').write_text(run('export',p/'x').stdout)
    full = run('import',p/'y',p/'full')
    print('full check',full.returncode,full.stderr.strip())

for n in (128,512):
    origin=Replica('d','a')
    origin.insert(0,'z'*n)
    packet=origin.export()
    ts=[]
    for size in (1,n):
        times=[]
        for _ in range(3):
            peer=Replica('d','b')
            start=perf_counter()
            for i in range(0,n,size):
                peer.receive(dict(packet,ops=packet['ops'][i:i+size]))
            times.append((perf_counter()-start)*1000)
            assert peer.text==origin.text
        ts.append(median(times))
    print('n',n,'singletons / batch median ms',*(round(x,2) for x in ts), 'ratio',round(ts[0]/ts[1],1))
