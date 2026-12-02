"""Intersect pinhole rays with three mirrors and opaque motifs on axial slides."""
import numpy as np

EPS = 1e-10
NAMES = ("estuary", "heron", "lantern", "sedges", "corner", "limit")

def mirror_planes(vertices):
    verts = np.asarray(vertices, dtype=float)
    edges = np.roll(verts, -1, axis=0) - verts
    normals = np.stack((-edges[:, 1], edges[:, 0]), axis=1)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    return verts, normals

def sample(texture, xy):
    # All scenery is authored in the fixed world rectangle [-1.6,1.6]^2.
    h, w = texture.shape[:2]
    u = np.clip(((xy[:, 0]+1.6)*w/3.2).astype(int), 0, w-1)
    v = np.clip(((1.6-xy[:, 1])*h/3.2).astype(int), 0, h-1)
    return texture[v, u]

def trace(origin, directions, vertices, slides, max_bounces=48, journal=False):
    """Return RGB, object id, reflection order, hit XY/Z, and optional event lists."""
    verts, normals = mirror_planes(vertices)
    d = np.array(directions, dtype=float).reshape(-1, 2).copy()
    n = len(d)
    p = np.tile(origin, (n, 1)).astype(float)
    z = np.zeros(n)
    depth = np.zeros(n, dtype=np.uint8)
    obj = np.full(n, -1, dtype=np.int8)
    rgb = np.tile([22, 32, 40], (n, 1)).astype(np.uint8)
    logs = [[] for _ in range(n)] if journal else None
    for stop, object_id, texture in slides:
        pending = np.flatnonzero(obj < 0)
        while len(pending):
            pos, vel = p[pending], d[pending]
            # Signed inward distance to each supporting line / outward speed.
            dist = np.stack([np.sum((pos-a)*normal, axis=1) for a, normal in zip(verts, normals)], axis=1)
            speed = vel @ normals.T
            times = np.full_like(speed, np.inf)
            np.divide(np.maximum(dist, 0), -speed, out=times, where=speed < -EPS)
            wall = np.argmin(times, axis=1)
            hit = times[np.arange(len(wall)), wall]
            cross = hit < stop-z[pending]-EPS
            arrived = pending[~cross]
            p[arrived] += d[arrived] * (stop-z[arrived,None])
            z[arrived] = stop
            rgba = sample(texture, p[arrived])
            opaque = rgba[:, 3] > 127
            picked = arrived[opaque]
            rgb[picked] = rgba[opaque, :3]
            obj[picked] = object_id
            items = pending[cross]
            if not len(items):
                break
            t, w = hit[cross], wall[cross]
            p[items] += d[items]*t[:, None]
            z[items] += t
            corner = (np.count_nonzero(np.abs(times[cross]-t[:,None]) <= EPS, axis=1) > 1)
            clipped = ~corner & (depth[items] == max_bounces)
            obj[items[corner]], obj[items[clipped]] = 4, 5
            ok = ~corner & ~clipped
            bounced = items[ok]
            normal = normals[w[ok]]
            d[bounced] -= 2*np.sum(d[bounced]*normal, axis=1)[:, None]*normal
            depth[bounced] += 1
            if journal:
                for i, wall_id in zip(bounced, w[ok]):
                    logs[i].append({"mirror": "ABC"[wall_id], "xyz": [*p[i].tolist(), float(z[i])]})
            pending = bounced
    return rgb, obj, depth, p, z, logs

def camera_rays(x, y, width, height, act):
    angle = np.deg2rad(act["roll"])
    u = ((np.asarray(x)+.5)/width-.5)*act["span"]
    v = (.5-(np.asarray(y)+.5)/height)*act["span"]*height/width
    return np.column_stack((u*np.cos(angle)-v*np.sin(angle)+act["aim"][0],
                            u*np.sin(angle)+v*np.cos(angle)+act["aim"][1]))
