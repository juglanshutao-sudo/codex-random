"""Compare both algorithms with an independent Qhull sweep using identical inputs."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.spatial import HalfspaceIntersection

ROOT = Path(__file__).resolve().parent

def truth(rows, low, high):
    angles = np.deg2rad([r['angle'] for r in rows])
    normals = np.column_stack([np.cos(angles),np.sin(angles)])
    h = np.array([r['energy'] for r in rows])
    varied = np.array([r['family']=='Diagonal' for r in rows])
    def active(x):
        hs = np.column_stack([normals,-h*np.where(varied,x,1)])
        return tuple(sorted(HalfspaceIntersection(hs,np.zeros(2)).dual_vertices.tolist()))
    # Both fixed examples have no known distinct events closer than 0.0007.
    xs=np.linspace(low,high,int(np.ceil((high-low)/0.00015))+1)
    previous=active(xs[0])
    transitions=[]
    for i in range(1,len(xs)):
        current=active(xs[i])
        if previous!=current:
            lo,hi=xs[i-1],xs[i]
            for _ in range(30):
                mid=(lo+hi)/2
                if active(mid)==previous:
                    lo=mid
                else:
                    hi=mid
            transitions.append({'value':(lo+hi)/2,'from':previous,'to':current})
        previous=current
    return transitions,len(xs)

def experiment(out):
    out.mkdir(parents=True,exist_ok=True)
    records=json.loads(subprocess.check_output(['node',ROOT/'event-benchmark.mjs'],text=True))
    refs={}
    for r in records:
        name=r['name']
        if name not in refs:
            rows=json.loads((ROOT/'examples'/f'{name}.json').read_text())
            events,samples=truth(rows,r['low'],r['high'])
            refs[name]=dict(inputs=rows,events=events,samples=samples)
        matched=set()
        errors=[]
        for br in r['brackets']:
            v=br.get('value',(br['low']+br['high'])/2)
            near=[(i,abs(e['value']-v)) for i,e in enumerate(refs[name]['events']) if abs(e['value']-v)<1e-7]
            assert len(near)==1 and near[0][0] not in matched,(br,near)
            matched.add(near[0][0])
            errors.append(near[0][1])
        r['errors']=errors
        r['misses']=len(refs[name]['events'])-len(matched)
        if r['method']=='interval':
            assert not r['misses'],r
        print(name,r['steps'],r['method'],'found',len(matched),'missed',r['misses'],
              'max_abs_error',f'{max(errors):.3g}','median_ms',round(r['median_ms'],3))
    assert len(refs['square']['events'])==2 and len(refs['split']['events'])==7
    (out/'events.json').write_text(json.dumps({'reference':refs,'runs':records},indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    experiment(parser.parse_args().out)
