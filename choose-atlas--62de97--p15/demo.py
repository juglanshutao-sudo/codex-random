"""Run the public CLI as independent processes across a checkpoint."""
from pathlib import Path
from tempfile import TemporaryDirectory
import itertools
import json
import subprocess
import sys
from time import perf_counter
from atlas import rank, total, unrank

def main():
    tool=Path(__file__).with_name("atlas.py")
    with TemporaryDirectory() as tmp:
        def run(*args):
            p=subprocess.run([sys.executable,"-B",str(tool),*map(str,args)],
                             cwd=tmp,check=True,capture_output=True,text=True)
            print('$ atlas',*args)
            if args[0]!='export':
                print(p.stdout.strip())
            return p.stdout
        run('init',9,3,7,4,'work.sqlite')
        run('step','work.sqlite',5)
        run('status','work.sqlite')
        run('step','work.sqlite',99)
        rows=[json.loads(line) for line in run('export','work.sqlite').splitlines()]
        oracle=list(itertools.combinations(range(9),3))
        assert [tuple(r['items']) for r in rows]==oracle[48:60]
        print('Export checked against itertools[48:60]. First and last rows:',rows[0],rows[-1])
    n,k=10**9,32
    midpoint=total(n,k)//2
    start=perf_counter()
    result=unrank(n,k,midpoint)
    assert rank(n,k,result)==midpoint
    print(f'{n=} {k=} midpoint rank has {len(str(midpoint))} digits; round-trip on Python {sys.version.split()[0]} took {perf_counter()-start:.6f} seconds')

if __name__=="__main__":
    main()
