"""Decode the shipped pulls and regenerate their vectors from the manifests."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

from PIL import Image, ImageStat


def check():
    records=[]
    folder = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as scratch:
        for path in sorted((folder/'editions').glob('*.json')):
            spec=json.loads(path.read_text())
            p=spec['recipe']
            argv=[sys.executable,str(folder/'edition.py'),'--out',scratch]
            for k in ('plate','seed','sites','passes','tide'):
                argv += ['--'+k,str(p[k])]
            subprocess.run(argv,check=True,stdout=subprocess.DEVNULL)
            saved=path.with_suffix('.svg').read_bytes()
            regen=(Path(scratch)/path.with_suffix('.svg').name).read_bytes()
            digest=hashlib.sha256(saved).hexdigest()
            assert digest==spec['svg_sha256'] and regen==saved
            root=ElementTree.fromstring(saved)
            meta=root.find('{http://www.w3.org/2000/svg}metadata')
            assert json.loads(meta.text)==p and len(root.findall('.//{http://www.w3.org/2000/svg}path'))>8
            png=path.with_suffix('.png')
            with Image.open(png) as image:
                image.load()
                assert image.size==(1200,1075)
                spread=ImageStat.Stat(image.convert('RGB')).stddev
                assert min(spread)>15
            energy=[s['mean_squared_distance'] for s in spec['iterations']]
            assert len(energy)==p['passes']+1 and all(b<=a+1e-10 for a,b in zip(energy,energy[1:]))
            records.append({'plate':p['plate'],'size':[1200,1075],'png_rgb_stddev':spread,
                            'svg_sha256':digest,'byte_exact_regeneration':True,
                            'energy_first':energy[0], 'energy_last':energy[-1],
                            'last_empty':spec['iterations'][-1]['empty_cells']})
    assert len(records)==3
    return records

if __name__=='__main__':
    print(json.dumps(check(),indent=2))
