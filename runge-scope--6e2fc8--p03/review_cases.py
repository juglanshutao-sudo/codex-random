"""Reproduce the submitted review cases and comparison between nested edge grids."""
import csv
import json
import subprocess
import sys
import tempfile
from decimal import Decimal
from math import fsum
from pathlib import Path

from interpolation import decimal_reference, make_basis, nodes

HERE = Path(__file__).resolve().parent


def read_rows(folder, name):
    with (folder/name).open() as f:
        return list(csv.DictReader(f))


def main():
    precision = []
    xs = nodes('uniform',49)
    for mode in ('binary64','auto'):
        q = -.99
        row = make_basis(xs,'fh',46,precision=mode)(q)
        signs = [1. if t >= 0 else -1. for t in row]
        ref = decimal_reference(xs,signs,q,'fh',46)
        value = fsum(map(abs,row))
        precision.append({'n':49,'local_degree':46,'layout':'uniform','method':'fh', 'mode':mode,'x':q,
                          'norm':value,'decimal_witness':str(ref),
                          'relative_gap':str(abs(Decimal.from_float(value)-ref)/abs(ref))})
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        for size, subdiv, functions in [(33,1,['runge']), (33,2,['runge']), (1001,2,['hidden_peak','runge'])]:
            folder = Path(tmp)/f'result-{size}-{subdiv}'
            args = ['--nodes','33','--grid',str(size),'--edge-subdivisions',str(subdiv),
                    '--layouts','uniform','--functions',*functions,'--seeds','7']
            proc = subprocess.run([sys.executable,str(HERE/'runge_scope.py'),*args,'--out',str(folder)],
                                  check=True,capture_output=True,text=True)
            cases.append({'args':args,'diagnostic':proc.stderr.strip(),
                          'coverage':read_rows(folder,'coverage.csv'),
                          'errors':read_rows(folder,'refinement.csv')})
    print(json.dumps({'witness_precision':precision,'edge_mesh':cases},indent=2))


if __name__=='__main__':
    main()
