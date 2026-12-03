"""Exercise the published CLI, reopen minimal editions and verify every source pixel."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image
from probe import probe

ROOT=Path(__file__).resolve().parent

def run(*args,ok=True):
    result=subprocess.run([sys.executable,'-B',str(ROOT/'swatch.py'),*map(str,args)],
                          text=True,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    assert result.returncode==(0 if ok else 2),(args,result.stdout,result.stderr)
    return result.stdout if ok else result.stderr.strip()


def verify():
    report={'oracle':probe(),'editions':{}}
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp=Path(tmpdir)
        for name in ('tideline','lichen'):
            demo=ROOT/'demo'/name
            original=json.loads((demo/'edition.json').read_text())
            saved=tmp/(name+'-minimal')
            saved.mkdir()
            for filename in ('source.png','edition.json'):
                shutil.copy(demo/filename,saved/filename)
            out=tmp/name
            run('replay',saved,out)
            for f in ('texture.png','straight.png','seams.png'):
                assert np.array_equal(np.array(Image.open(out/f)),np.array(Image.open(demo/f)))
            with np.load(out/'provenance.npz') as m:
                px=np.array(Image.open(out/'texture.png'))
                src=np.array(Image.open(out/'source.png'))
                table=np.array(original['placements'])
                yy,xx=np.indices(px.shape[:2])
                ox,oy,sx,sy=table[m['block_id']].transpose(2,0,1)
                assert np.all(m['block_id']>=0)
                assert np.all(m['source_x']==xx-ox+sx) and np.all(m['source_y']==yy-oy+sy)
                assert np.array_equal(px,src[m['source_y'],m['source_x']])
            rerun=tmp/(name+'-seed')
            run('make',demo/'source.png',rerun,'--seed',original['parameters']['seed'])
            assert json.loads((rerun/'edition.json').read_text())['hashes']==original['hashes']
            report['editions'][name]={'verified_pixels':int(xx.size),'placements':len(table),
                'result':original['metrics'],'same_seed_equal':True,'minimal_replay_equal':True}
        a=tmp/'lichen'
        b=tmp/'variant'
        run('vary',a,b,'--seed',404,'--block',32,'--overlap',12,'--width',111,'--height',79)
        assert Image.open(b/'texture.png').size==(111,79)
        report['variant_trace']=json.loads(run('trace',b,110,78,'--png',tmp/'witness.png'))
        report['errors']={
            'existing_output':run('vary',a,b,ok=False).split(';')[-1].strip(),
            'bad_overlap':run('vary',a,tmp/'invalid','--overlap',48,ok=False),
            'bad_coordinate':run('trace',b,-1,0,ok=False)}
        src=Image.open(a/'source.png').copy()
        src.putpixel((0,0),(0,0,0))
        src.save(a/'source.png')
        report['errors']['changed_source']=run('replay',a,tmp/'invalid',ok=False)
        assert not (tmp/'invalid').exists()
        single=tmp/'single'
        run('make',ROOT/'samples'/'lichen.png',single,'--width',1,'--height',1)
        assert json.loads((single/'edition.json').read_text())['metrics']['dynamic']['edges']==0
    return report


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
