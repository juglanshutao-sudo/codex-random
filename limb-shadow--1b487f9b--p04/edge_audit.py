"""Reproduce all V1 review counterexamples and endpoint diagnostics through the CLI."""
import json
import subprocess
import sys

CASES = [
    (.99999, 0., 0., 8), (.99999999, 0., 0., 64), (.999999, .000001, 0., 8),
    (.9999999999, 1e-10, .1, 64), (1e-9, .7, 0., 64), (1e-9, .5, 0., 64),
    (1e-9, .5, .6, 64), (1., 1e-20, 1., 64), (1e-200, .5, .6, 64),
    (1., 0., 1., 64), (.08, 1.08, .6, 64), (1e-110, 1., .6, 64),
]

if __name__ == '__main__':
    print('k,b,u,n,depth,visible_flux,inference_status,inferred_k')
    for k,b,u,n in CASES:
        cmd = [sys.executable,'-B','experiment.py','measure','--k',str(k),'--b',str(b),
               '--u',str(u),'--n',str(n)]
        r = json.loads(subprocess.check_output(cmd))
        keys = ('k','b','u','n','depth','visible_flux','inference_status','inferred_k')
        print(','.join(str(r[key]) if r[key] is not None else '' for key in keys))
