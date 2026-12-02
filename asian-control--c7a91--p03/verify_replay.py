"""Rerun both study workflows and audit all trial, reference and inferential values."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from study import bootstrap, decision


def read_rows(path):
    with path.open() as f:
        return [{k:v for k,v in r.items() if not k.endswith('_ms') and k!='ms'}
                for r in csv.DictReader(f)]


def stable(s):
    if not isinstance(s, dict):
        return s
    volatile = {'sha256','provenance_note','environment'}
    return {k:stable(v) for k,v in s.items() if not k.endswith('_ms') and k not in volatile}


def main():
    root=Path(__file__).resolve().parent
    checked={}
    with TemporaryDirectory() as tmp:
        for name,script in [('study','study.py'),('bounded','bounded_study.py')]:
            dest=Path(tmp)/name
            subprocess.run([sys.executable,'-B',str(root/script),'--out',str(dest)],
                           check=True,stdout=subprocess.DEVNULL)
            saved=root/'evidence'/name
            checked[name]={}
            for file in ('trials.csv','reference.csv'):
                rows=read_rows(saved/file)
                if rows!=read_rows(dest/file):
                    raise ValueError(f'{name}/{file}: differing rows')
                checked[name][file]=len(rows)
            if stable(json.loads((saved/'summary.json').read_text())) != stable(json.loads((dest/'summary.json').read_text())):
                raise ValueError(f'{name}: differing inferential summaries')
            checked[name]['inference']='matches'
            if (saved/'diagnostic.png').read_bytes() != (dest/'diagnostic.png').read_bytes():
                raise ValueError(f'{name}: differing plot')
            checked[name]['plot']='matches'
            if name=='bounded' and read_rows(saved/'reachable-stress.csv')!=read_rows(dest/'reachable-stress.csv'):
                raise ValueError('differing reachable-path stresses')
    ratio,diff,bad=bootstrap(np.array([0.,1.]),np.array([.1,.3]),np.array([.1,.2]),
                             SimpleNamespace(seed=1,bootstrap=1000))
    checked['undefined_stress']=dict(ratio_interval=ratio,price_interval=diff,undefined=bad,
                                     price_contradiction=decision(None,[.1,.2]))
    print(json.dumps(checked,indent=2))


if __name__=='__main__':
    main()
