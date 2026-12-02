"""Report analytical and singular cases using the same geometry as the plates."""
import json
import numpy as np
from optics import intersections, mirror, reflect


def probe():
    results = {}
    spec = {'axes':[1,1], 'modes':[]}
    for n in [33,65,129,257,513]:
        t = np.linspace(-1.4,1.4,n)
        p,tan = mirror(t,spec)
        ray = reflect(p,tan,{'kind':'parallel','angle':0})
        q = intersections(p,ray,3)
        m = (t[:-1]+t[1:])/2
        analytic = np.column_stack((3*np.cos(m)-np.cos(3*m),3*np.sin(m)-np.sin(3*m)))/4
        results[f'circle_{n}_max_error'] = float(np.max(np.linalg.norm(q-analytic,axis=1)))
    assert results['circle_257_max_error'] < results['circle_33_max_error']/50
    assert results['circle_513_max_error'] < 3e-5
    ray = reflect(p,tan,{'kind':'point','angle':0,'radius':0})
    results['central_source_error'] = float(np.max(np.linalg.norm(intersections(p,ray,3),axis=1)))
    assert results['central_source_error'] < 1e-10
    x = np.linspace(-2,2,101)
    p = np.column_stack((x,x*x/4))
    tan = np.column_stack((np.ones_like(x),x/2))
    ray = reflect(p,tan,{'kind':'parallel','angle':-90})
    results['parabola_focus_error'] = float(np.max(np.linalg.norm(intersections(p,ray,5)-[0,1],axis=1)))
    assert results['parabola_focus_error'] < 1e-10
    p[:,1] = 0
    tan[:,1] = 0
    ray = reflect(p,tan,{'kind':'parallel','angle':-60})
    results['flat_forward_intersections'] = int(np.isfinite(intersections(p,ray,5)[:,0]).sum())
    assert results['flat_forward_intersections'] == 0
    t = np.linspace(-1,1,99)
    p,tan = mirror(t,spec)
    ray = reflect(p,tan,{'kind':'parallel','angle':180})
    assert not np.isfinite(intersections(p,ray,3)).any()
    results['backward_branch_rejected'] = True
    ray = reflect(p,tan,{'kind':'point','angle':0,'radius':1})
    assert np.isnan(ray[len(t)//2]).all()
    assert np.isnan(intersections(p,ray,3)[len(t)//2-1:len(t)//2+1]).all()
    results['coincident_emitter_neighbors_rejected'] = True
    return results


if __name__ == '__main__':
    print(json.dumps(probe(),indent=2))
