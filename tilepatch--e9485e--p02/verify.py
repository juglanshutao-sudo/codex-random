"""Rebuild the sample via CLI and reproduce checked-in synthetic measurements."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

from experiment import measure

ROOT = Path(__file__).resolve().parent


def rows(file):
    with file.open(newline='') as f:
        return list(csv.DictReader(f))


def run(*command, expected=0):
    p = subprocess.run([sys.executable, *map(str,command)],cwd=ROOT,
                       text=True,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    if p.returncode != expected:
        raise RuntimeError(p.stderr or p.stdout)
    return p.stdout


def require(test, label):
    if not test:
        raise RuntimeError(label)


def main():
    run('-m','unittest','-v')
    with TemporaryDirectory() as temp:
        t=Path(temp)
        source=ROOT/'examples/ridge.csv'
        sample=ROOT/'examples/ridge.tpa'
        run('tilepatch.py','pack',source,t/'rebuilt.tpa','--tile',16)
        require((t/'rebuilt.tpa').read_bytes()==sample.read_bytes(),'sample archive drift')
        stats=json.loads(run('tilepatch.py','read',sample,t/'cut.csv','--window',12,13,22,21))
        require(stats['tiles_read']==4 and stats['bytes_read']==1103,'wrong I/O footprint')
        require((t/'cut.csv').read_bytes()==(ROOT/'examples/window.csv').read_bytes(),'ROI drift')
        run('tilepatch.py','read',sample,t/'full.csv')
        require((t/'full.csv').read_bytes()==source.read_bytes(),'full CLI decode')
        run('tilepatch.py','read',sample,t/'cut.csv','--window',-1,0,5,7,expected=2)
        require((t/'cut.csv').read_bytes()==(ROOT/'examples/window.csv').read_bytes(),'failed extract overwrote output')
        run("tilepatch.py","pack",source,t/"adaptive.tpa","--tile",16,"--method","adaptive")
        run("tilepatch.py","read",t/"adaptive.tpa",t/"adaptive.csv")
        require((t/"adaptive.csv").read_bytes()==source.read_bytes(), "adaptive CLI decode")
        run("-O","adaptive_study.py","--out",t/"v3.csv")
        if json.loads((ROOT/"evidence/run/summary.json").read_text())["zlib_runtime"] == zlib.ZLIB_RUNTIME_VERSION:
            require((t/"v3.csv").read_bytes()==(ROOT/"evidence/v3/adaptive.csv").read_bytes(),"adaptive sizes or I/O changed")
        observed=measure(t)
        reference=json.loads((ROOT/'evidence/run/summary.json').read_text())
        same_zlib=reference['zlib_runtime']==zlib.ZLIB_RUNTIME_VERSION
        for name in ('sizes.csv','reads.csv'):
            reference_rows=[r for r in rows(ROOT/'evidence/run'/name) if r['group']!='Jacksboro']
            measured=rows(t/name)
            if not same_zlib:
                deterministic={'tilepatch','nopatch','raw'}
                reference_rows=[r for r in reference_rows if r['method'] in deterministic]
                measured=[r for r in measured if r['method'] in deterministic]
            require(reference_rows==measured,f'{name} changed')
    print('Unit, CLI, atomic failure, cold I/O and synthetic reproduction passed.')
    print(json.dumps(observed,indent=2))
    if not same_zlib:
        print('Runtime zlib differs: reference byte comparison covered non-zlib codecs.')

if __name__ == '__main__':
    main()
