"""Reopen a binary regular-grid relief STL. No exporter state or imports."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np


def inspect(path):
    size = path.stat().st_size
    with path.open("rb") as stream:
        header = stream.read(84)
        if len(header) != 84:
            raise ValueError("short binary STL")
        count, = struct.unpack_from("<I", header, 80)
        if size != 84 + 50*count or not 4 <= count <= 150000:
            raise ValueError("invalid STL length or triangle budget")
        raw = stream.read()
    # Skip per-facet attribute bytes by giving NumPy the actual record stride.
    records = np.ndarray((count,12), dtype="<f4", buffer=raw, strides=(50,4)).astype(float)
    if not np.isfinite(records).all():
        raise ValueError("nonfinite STL component")
    tri = records[:,3:].reshape(-1,3,3)
    vertices, index = np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    face = index.reshape(-1,3)
    cross = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    areas2 = np.linalg.norm(cross,axis=1)
    if np.any(areas2 == 0):
        raise ValueError("degenerate facet")
    if not np.allclose(records[:,:3], cross / areas2[:,None], atol=1e-5):
        raise ValueError("stored normals disagree with triangle winding")
    edges = np.concatenate((face[:,[0,1]], face[:,[1,2]], face[:,[2,0]]))
    undirected, counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    if not np.all(counts == 2) or np.unique(edges,axis=0).shape[0] != len(edges):
        raise ValueError("open seam, nonmanifold edge, or inconsistent winding")
    euler = len(vertices) - len(undirected) + count
    volume = np.einsum("ij,ij->",tri[:,0],cross)/6
    if euler != 2 or volume <= 0:
        raise ValueError("expected one outward genus-zero plate")
    # Each lateral grid position must have a bottom and a top. Reconstruct thickness
    # in increasing STL y, x order, independently of vertex and facet order.
    x = np.unique(vertices[:,0])
    y = np.unique(vertices[:,1])
    if len(x)*len(y)*2 != len(vertices):
        raise ValueError("not a regular height-field plate")
    sample_index = np.searchsorted(y,vertices[:,1])*len(x) + np.searchsorted(x,vertices[:,0])
    if not (np.bincount(sample_index, minlength=len(y)*len(x)) == 2).all():
        raise ValueError("expected exactly two surface heights at each grid point")
    lo = np.full((len(y)*len(x),), np.inf)
    hi = -lo.copy()
    np.minimum.at(lo,sample_index,vertices[:,2])
    np.maximum.at(hi,sample_index,vertices[:,2])
    if np.any(lo!=0) or np.any(hi<=lo):
        raise ValueError("expected a z=0 back with strictly positive thickness")
    heights = (hi-lo).reshape(len(y),len(x))
    report = {"facets":count,"vertices":len(vertices), "undirected_edges":len(undirected),
              "euler":euler, "signed_volume_mm3":float(volume),"grid_rows_cols":list(heights.shape),
              "width_mm":float(x[-1]-x[0]),"height_mm":float(y[-1]-y[0]),
              "min_thickness_mm":float(heights.min()),"max_thickness_mm":float(heights.max())}
    return report, heights, tri


def measure_ray(tri, x, y):
    """Intersect a vertical ray against actual projected facets, including off-grid positions."""
    u, v = tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]
    det = u[:,0]*v[:,1]-u[:,1]*v[:,0]
    keep = det != 0
    u,v,det,origin = u[keep],v[keep],det[keep],tri[keep,0]
    dx,dy = x-origin[:,0],y-origin[:,1]
    a = (dx*v[:,1]-dy*v[:,0])/det
    b = (u[:,0]*dy-u[:,1]*dx)/det
    hit = (a>=-1e-10)&(b>=-1e-10)&(a+b<=1+1e-10)
    z = origin[hit,2]+a[hit]*u[hit,2]+b[hit]*v[hit,2]
    if not len(z):
        raise ValueError("ray misses plate")
    return float(np.ptp(z))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stl",type=Path)
    ap.add_argument("--at",nargs=2,type=float,metavar=("X_MM","Y_MM"))
    args = ap.parse_args()
    try:
        summary, _, triangles = inspect(args.stl)
        if args.at:
            summary["ray_thickness_mm"] = measure_ray(triangles,*args.at)
        print(json.dumps(summary,indent=2))
    except (ValueError,OSError) as exc:
        ap.exit(2,f"STL inspection: {exc}\n")
