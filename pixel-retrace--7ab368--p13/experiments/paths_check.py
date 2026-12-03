"""Reopen every generated path; probe budget, zero edits and tampered checkpoints."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
ribbon=ROOT/'examples/ribbons.loom'
def cli(command,*args,code=0):
    p=subprocess.run([sys.executable,'-B',str(ROOT/command),*map(str,args)],text=True,capture_output=True)
    assert p.returncode==code,(p.args,p.stdout,p.stderr)
    return p.stdout

def main():
    args=(ribbon,'--want','0,0=b','--want','4,0=c','--pin','2,0','--depth','2','--keep','24')
    result=json.loads(cli('search.py',*args))
    assert result==json.loads((ROOT/'evidence/v3/search.json').read_text())
    assert result['counters']['solutions']==8 and result['distinct_final_sources']==8
    with TemporaryDirectory() as tmp:
        out=Path(tmp)
        for i,candidate in enumerate(result['paths'],1):
            recipe=out/f'p{i}.json';final=out/f'r{i}.loom'
            cli('search.py',*args,'--pick',i,'--out',recipe)
            cli('paths.py','replay',ribbon,recipe,'--write',final)
            frame=cli('retrace.py','render',final).strip()
            assert frame==candidate['after'][0] and (frame[0],frame[2],frame[4])==('b','a','c')
        path=json.loads(recipe.read_text())
        path['steps'][0]['after']=['forged'];bad=out/'bad.json';bad.write_text(json.dumps(path))
        cli('paths.py','replay',ribbon,bad,'--write',out/'failed.loom',code=2)
        assert not (out/'failed.loom').exists()
        crlf=out/'crlf.loom';crlf.write_bytes(ribbon.read_bytes().replace(b'\n',b'\r\n'))
        cli('paths.py','replay',crlf,recipe,code=2)
        spent=json.loads(cli('search.py',*args,'--budget','1'))
        assert spent==json.loads((ROOT/'evidence/v3/partial.json').read_text())
        assert spent['stop']=='budget' and spent['counters']['anchor_expansions']==1
        shallow=json.loads(cli('search.py',*args,'--depth','1'))
        assert shallow['stop']=='domain_complete_within_depth' and shallow['counters']['solutions']==0
        noop=out/'noop.json'
        already=json.loads(cli('search.py',ribbon,'--want','0,0=a','--pick',1,'--out',noop))
        assert already['counters']['anchor_expansions']==0 and already['paths'][0]['steps']==[]
        assert 'aaaaaa' in cli('paths.py','replay',ribbon,noop)
    print('8/8 ranked source paths replayed; 0, 1 and 2 steps; budget and depth distinguished; tamper and CRLF rejected.')


if __name__=='__main__':
    main()
