"""Exhaustively test an unequal-capacity design and a disconnected treatment."""
from pathlib import Path
import itertools,json,sys,tempfile,subprocess
root=Path(sys.argv[1]).resolve()
blocks={'abc':list('ABC'),'bcd':list('BCD'),'ad':list('AD'),'single':['C'],'bd':list('BD')}
def together(a,b,deleted):
    seen={a}
    while True:
        nxt=set(seen)
        for k,m in blocks.items():
            if k not in deleted and seen.intersection(m):nxt.update(m)
        if nxt==seen:return b in seen
        seen=nxt
with tempfile.TemporaryDirectory() as tmp:
    source=Path(tmp,'mixed.json');source.write_text(json.dumps({'treatments':list('ABCDE'),'blocks':blocks}))
    for a,b in itertools.combinations('ABCDE',2):
        result=json.loads(subprocess.check_output([sys.executable,'-B',str(root/'aftershock.py'),'cut',str(source),'--pair',a,b,'--json']))
        k=next(n for n in range(len(blocks)+1) if any(not together(a,b,d) for d in itertools.combinations(blocks,n)))
        assert result['cut_certificate']['minimum_lost_blocks']==k
        assert not together(a,b,result['cut_certificate']['cut_blocks'])
        print(a+b,k)
