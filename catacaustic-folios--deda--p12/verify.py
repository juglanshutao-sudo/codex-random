"""Exercise public CLI, recipe changes, export failure and shipped animation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image

from probe import probe

ROOT = Path(__file__).resolve().parent


def run(*args, status=0):
    result = subprocess.run([sys.executable,str(ROOT/'folio.py'),*map(str,args)],capture_output=True,text=True)
    assert result.returncode==status,(args,result.stderr)
    return result


def verify():
    probe()
    out = {}
    for path in sorted((ROOT/'editions').glob('*.png')):
        with Image.open(path) as image:
            image.load()
            assert image.size==(960,1114)
            out[path.name] = {'size':image.size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    assert len(out)==3
    with Image.open(ROOT/'editions/02-suture.webp') as image:
        assert image.n_frames==48 and image.info['loop']==0
        sampled = []
        for idx in range(image.n_frames):
            image.seek(idx)
            sampled.append(np.asarray(image.convert('RGB').crop((0,30,460,420)).resize((115,97)),dtype=float))
        differences = [float(np.abs(a-sampled[(i+1)%len(sampled)]).mean()) for i,a in enumerate(sampled)]
        assert min(differences)>0 and np.abs(sampled[12]-sampled[36]).mean()>6
        out['motion'] = {'frames':len(sampled),'size':image.size,'min_adjacent_mean_abs_rgb':min(differences),
                         'quarter_to_three_quarters_mean_abs_rgb':float(np.abs(sampled[12]-sampled[36]).mean())}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        spec = json.loads((ROOT/'recipes/01-perihelion.json').read_text())
        src = folder/'edit.json'
        src.write_text(json.dumps(spec))
        dest = folder/'new'/'test.png'
        run(src,dest,'--width','320')
        first = dest.read_bytes()
        run(src,dest,'--width','320')
        assert dest.read_bytes()==first
        spec['mirror']['modes'] = [[2,.14,30]]
        spec['source']['angle'] += 12
        src.write_text(json.dumps(spec))
        run(src,dest,'--width','320')
        second = dest.read_bytes()
        assert first!=second
        spec['reach'] = -1
        src.write_text(json.dumps(spec))
        assert 'invalid ray reach' in run(src,dest,'--width','320',status=2).stderr
        assert dest.read_bytes()==second
        run(src,folder/'bad.jpg',status=2)
        run(src,folder/'bad.png','--width','3',status=2)
        assert not (folder/'bad.png').exists()
        out['cli'] = 'same recipe reproduced; edited mirror and source changed pixels; invalid recipe preserved prior output; invalid format and size rejected'
    return out


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
