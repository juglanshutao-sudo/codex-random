"""Original island plates, sampled mass, and discrete weighted Lloyd relaxation."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates

WIDTH, HEIGHT = 840, 650
STEP = 2

# Coordinates in the plate's unit square, radii in fractions of plate width/height.
# Tilt and overlap are applied after a seeded local deformation.
RIDGES = {
    'narrows': [
        (.30,.29,.16,.086,-.65,1.0),(.44,.37,.14,.105,.54,1.08),
        (.56,.44,.13,.085,-.10,.94),(.66,.60,.14,.09,.68,1.05),
        (.71,.73,.105,.06,.20,.83),(.22,.56,.068,.055,-.7,.84),
        (.20,.69,.038,.067,-.34,.87),(.77,.36,.068,.042,-.72,.8),
        (.83,.28,.034,.036,.1,.83),(.50,.75,.039,.030,-.2,.80)],
    'caldera': [
        (.35,.28,.14,.07,-.40,1.08),(.52,.24,.13,.067,-.20,1.1),
        (.66,.32,.116,.071,.72,1.02),(.72,.47,.091,.071,1.08,1.12),
        (.70,.61,.075,.082,.25,1.05),(.57,.70,.094,.048,-.15,.96),
        (.42,.68,.067,.044,.55,.91),(.29,.58,.041,.049,-.3,.87),
        (.25,.42,.064,.093,.1,.99),(.17,.70,.033,.048,.35,.79)],
    'skerries': [
        (.23,.64,.113,.043,-.82,1.13),(.31,.57,.104,.057,-.83,1.07),
        (.37,.43,.151,.049,-.65,1.05),(.52,.43,.135,.053,-.85,.98),
        (.55,.64,.16,.053,-.82,1.12),(.69,.55,.103,.040,-.87,.99),
        (.72,.33,.13,.047,-.77,1.03),(.82,.28,.065,.033,-.74,.92),
        (.31,.24,.064,.037,-.72,.91),(.77,.71,.062,.028,-.65,.78)]
}


def terrain(seed, plate):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:HEIGHT+1:STEP, 0:WIDTH+1:STEP]
    u, v = x / WIDTH, y / HEIGHT

    def noise(scale):
        # Smooth seeded lattice noise sampled in plate units.
        lattice = rng.uniform(-1, 1, (scale + 4, scale + 4))
        return map_coordinates(lattice, [1 + v*scale, 1 + u*scale], order=3, mode='nearest')

    wx = u + .043*noise(4) + .016*noise(10)
    wy = v + .043*noise(4) + .016*noise(10)
    hills = []
    for cx, cy, rx, ry, tilt, amp in RIDGES[plate]:
        cx, cy = np.array((cx,cy)) + rng.uniform(-.019,.019,2)
        tilt += rng.uniform(-.22,.22)
        dx, dy = wx-cx, wy-cy
        a = (dx*np.cos(tilt) + dy*np.sin(tilt))/rx
        b = (-dx*np.sin(tilt) + dy*np.cos(tilt))/ry
        hills.append(amp*np.exp(-.78*(a*a + b*b)))
    heights = np.sort(hills, axis=0)
    z = heights[-1] + .19*heights[-2] + .16*noise(8) + .075*noise(18) + .044*noise(39) + .021*noise(68)
    return x, y, z


def sampled_mass(x, y, z, tide):
    # Assign additional ink to leeward slopes. A narrow mass band retains small reefs.
    gy, gx = np.gradient(gaussian_filter(z, 1.6), STEP)
    shadow = np.clip(.55 + 27*(gx*.70+gy*.56), 0, 1)
    land = np.clip((z-tide)*3.2, 0, 1)
    coast = np.exp(-((z-tide+.018)/.037)**2)
    density = land*(.22 + .78*shadow)**2 + .20*coast
    active = density > .002
    return np.column_stack((x[active], y[active])), density[active], shadow


def initial_sites(samples, weights, count, seed):
    if count > len(samples):
        raise ValueError('more marks than available positive mass samples')
    rng = np.random.default_rng(seed)
    prob = np.sqrt(weights)
    ix = rng.choice(len(weights), size=count, replace=False, p=prob/prob.sum())
    return samples[ix].astype(float)


def relax(samples, weights, sites, passes):
    """Mass-weighted means decrease the fixed-sample squared-distance objective."""
    history = []
    sites = np.array(sites, dtype=float, copy=True)
    for step in range(passes+1):
        dist, labels = cKDTree(sites).query(samples)
        mass = np.bincount(labels, weights, minlength=len(sites))
        residual = weights * dist**2
        empty = mass == 0
        history.append({'step':step, 'mean_squared_distance':float(residual.sum()/weights.sum()),
                        'empty_cells':int(empty.sum())})
        if step == passes:
            break
        for axis in (0,1):
            moments = np.bincount(labels, weights*samples[:,axis], minlength=len(sites))
            sites[~empty,axis] = moments[~empty]/mass[~empty]
        if empty.any():
            # Empty cells carry no objective. Reintroduce them at distinct samples
            # with largest residual after the occupied centers have moved.
            new_dist = cKDTree(sites[~empty]).query(samples)[0]
            order = np.argsort(-weights*new_dist**2, kind='stable')
            sites[empty] = samples[order[:empty.sum()]]
    return sites, history
