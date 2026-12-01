"""Regenerate the compared edition labels and verify archived V1 pull hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from PIL import Image

ROOT=Path(__file__).resolve().parent


def check(proof=None):
    rows=[]
    crops=[]
    with TemporaryDirectory() as scratch:
        dest=Path(scratch)
        for passes,tide in [(0,'0.42'),(16,'0.42'),(16,'0.42000000000000004')]:
            args=[sys.executable,str(ROOT/'edition.py'),'--out',str(dest),'--passes',str(passes),'--tide',tide]
            if proof:
                args.append('--png')
            subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
            base=f'narrows-741-4300m-{passes}p-t{tide}'
            tree=ElementTree.parse(dest/(base+'.svg'))
            captions=[node.text for node in tree.iter('{http://www.w3.org/2000/svg}text')]
            assert f'Tide {tide} · {passes} passes' in captions and 'Seed 741 · 4,300 sites' in captions
            rows.append(captions[-3:])
            if proof:
                with Image.open(dest/(base+'.png')) as im:
                    crops.append(im.convert('RGB').crop((745,919,1145,1010)))
        assert len({row[-1] for row in rows})==3
        baseline=json.loads((ROOT/'evidence/v1-editions.json').read_text())
        legacy=[]
        for v1 in baseline:
            recipe=json.loads(next((ROOT/'editions').glob(v1['plate']+'*.json')).read_text())['recipe']
            args=[sys.executable,str(ROOT/'edition.py'),'--out',str(dest),'--format-version','1']
            for k in ('plate','seed','passes','tide','sites'):
                args.extend(['--'+k,str(recipe[k])])
            subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
            svg=next(dest.glob(recipe['plate']+'*-v1.svg'))
            digest=hashlib.sha256(svg.read_bytes()).hexdigest()
            assert digest==v1['svg_sha256']
            legacy.append(digest)
    if proof:
        sheet=Image.new('RGB',(400,len(crops)*98),'#f5efdc')
        for i,crop in enumerate(crops):
            sheet.paste(crop,(0,i*98))
        sheet.save(proof)
    return {'visible_captions':rows,'archived_v1_sha256':legacy}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--proof',type=Path,help='save a strip of actual printed captions')
    print(json.dumps(check(p.parse_args().proof),indent=2))
