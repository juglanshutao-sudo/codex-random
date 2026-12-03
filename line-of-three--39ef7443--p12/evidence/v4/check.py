"""Exercise the public read and budget commands on both physically edited plates."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import subprocess
import sys

here=Path(__file__).resolve().parent
root=here.parents[1]
def run(*args):
    return subprocess.run([sys.executable,'press.py',*map(str,args)],cwd=root,
                          text=True,capture_output=True)

with TemporaryDirectory() as tmp:
    for name in ('swapped','shifted'):
        svg=here/(name+'.svg')
        destination=Path(tmp)/name
        read=run('read',svg,4,5)
        budget=run('budget',svg,15,32,1,destination)
        print(name,'read exit',read.returncode,'budget exit',budget.returncode)
        if name=='swapped':
            assert read.returncode==budget.returncode==2
            assert 'paper order' in read.stderr and not destination.exists()
            print(read.stderr.strip(),'; budget file exists:',(destination/'budget.json').exists())
        else:
            assert read.returncode==budget.returncode==0
            val=json.loads(read.stdout)['read']
            result=json.loads((destination/'budget.json').read_text())
            # Original two endpoint marks, read from the known printed ink plate.
            import xml.etree.ElementTree as ET
            n='{http://www.w3.org/2000/svg}'
            gc=ET.parse(root/'demo/ink/plate.svg').find(f".//{n}g[@id='ruler-C']")
            coords={t.text:float(t.get('y')) for t in gc.iter(n+'text')}
            mm_per_nat=(coords['200']-coords['2'])/math.log(100)
            expected=20*math.exp(-.75/mm_per_nat)
            assert abs(expected-val)<1e-6 and result['certified']
            print('reading',val,'endpoint analytic',expected,
                  '15–32 mL ±1 certified:',result['certified'])
