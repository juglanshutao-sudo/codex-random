"""Small independent oracles and the registered mechanism trial."""
import json
import numpy as np
from terrain import terrain, sampled_mass, initial_sites, relax


def run():
    # A single cell's mass centroid is known without any nearest-neighbor code.
    samples = np.array([[0.,0.], [3.,0.], [0.,3.]])
    weights = np.array([1.,2.,3.])
    site, _ = relax(samples, weights, [[1,1]], 2)
    np.testing.assert_allclose(site[0], [1,1.5])
    # Duplicate centers intentionally create otherwise rare empty cells.
    sites, empty_run = relax(samples, weights, [[0,0]]*3, 4)
    assert empty_run[0]['empty_cells'] == 2 and empty_run[-1]['empty_cells'] == 0
    assert len(np.unique(sites, axis=0)) == 3 and empty_run[-1]['mean_squared_distance'] == 0
    x,y,z = terrain(741,'narrows')
    mass, w, _ = sampled_mass(x,y,z,.42)
    start = initial_sites(mass,w,1400,741)
    sites, history = relax(mass,w,start,12)
    duplicate, second_run = relax(mass,w,start,12)
    np.testing.assert_array_equal(sites, duplicate)
    assert history == second_run
    energy = [r['mean_squared_distance'] for r in history]
    assert all(b <= a+1e-10 for a,b in zip(energy, energy[1:]))
    assert energy[-1] < .82*energy[0] and history[-1]['empty_cells'] == 0
    # Brute-force nearest-center calculation on a sample subset checks the tree.
    from scipy.spatial import cKDTree
    checks = mass[::201]
    expected = ((checks[:,None,:]-sites[None,:,:])**2).sum(axis=2).min(axis=1)
    np.testing.assert_allclose(cKDTree(sites).query(checks)[0]**2, expected)
    return {'seed':741, 'samples':len(w), 'marks':1400, 'grid_step':2,
            'known_centroid':site.tolist(), 'empty_fixture':empty_run,
            'oracle_points':len(checks), 'seed_repeat_exact':True, 'lloyd':history}

if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
