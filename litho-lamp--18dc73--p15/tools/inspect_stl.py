"""Independent file inspection via VTK; intentionally imports no generator code."""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image
import vtk
from vtk.util.numpy_support import vtk_to_numpy

ROOT = Path(__file__).resolve().parents[1]

def open_mesh(path):
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    poly = reader.GetOutput()
    points = vtk_to_numpy(poly.GetPoints().GetData()).astype(float)
    faces = vtk_to_numpy(poly.GetPolys().GetConnectivityArray()).reshape(-1,3)
    p = points[faces]
    cross = np.cross(p[:,1]-p[:,0], p[:,2]-p[:,0])
    lengths = np.linalg.norm(cross, axis=1)
    volume = np.einsum("ij,ij->", p[:,0], cross)/6
    edges = np.concatenate((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
    unique, inverse, counts = np.unique(np.sort(edges,axis=1), axis=0, return_inverse=True, return_counts=True)
    direction = np.bincount(inverse, weights=np.where(edges[:,0]<edges[:,1],1,-1))
    connectivity = vtk.vtkPolyDataConnectivityFilter()
    connectivity.SetInputData(poly)
    connectivity.SetExtractionModeToAllRegions()
    connectivity.Update()
    stats = {
        "reader":"VTK "+vtk.VTK_VERSION, "file":path.name, "triangles":len(faces),
        "unique_edges":len(unique),"edges_without_two_faces":int((counts!=2).sum()),
        "edges_with_inconsistent_winding":int((direction!=0).sum()),"degenerate_faces":int((lengths==0).sum()),
        "connected_shells":connectivity.GetNumberOfExtractedRegions(),
        "signed_volume_mm3":round(volume,2), "bounds_mm":[round(x,5) for x in poly.GetBounds()],
        "euler_characteristic":len(points)-len(unique)+len(faces)
    }
    assert counts.min()==counts.max()==2 and not direction.any() and np.all(lengths>0)
    assert volume>0 and stats["connected_shells"]==1 and stats["euler_characteristic"]==2
    return points, stats

points, panel = open_mesh(ROOT/"demo/heron/panel.stl")
_, coupon = open_mesh(ROOT/"demo/staircase.stl")
assert np.allclose(panel["bounds_mm"], [0,78,0,103.5,0,3.2])
assert np.allclose(coupon["bounds_mm"], [0,70,0,14,0,3.2])
top = points[points[:,2]>0]
xx, xi = np.unique(top[:,0], return_inverse=True)
yy, yi = np.unique(top[:,1], return_inverse=True)
assert (len(xx), len(yy)) == (105, 139)
z = np.full((len(yy),len(xx)), np.nan)
z[len(yy)-1-yi, xi] = top[:,2]
assert np.isfinite(z).all() and np.isclose(z.min(),.8)
with (ROOT/"examples/illustrative.csv").open() as csvfile:
    rows = list(csv.DictReader(csvfile))
thick = [float(row["thickness_mm"]) for row in rows]
trans = [float(row["transmission"]) for row in rows]
brightness = np.interp(z,thick,trans)
preview = np.rint(255*(1.099*brightness**.45-.099)).astype("u1")
saved = np.asarray(Image.open(ROOT/"demo/heron/predicted.pgm"))
delta = int(np.abs(preview.astype(int)-saved).max())
assert delta <= 1
Image.fromarray(preview).save(ROOT/"evidence/stl-readback.png")
data = {"panel":panel, "staircase":coupon,
        "readback":{"top_vertices":len(top), "min_surface_mm":round(z.min(),4),
        "max_surface_mm":round(z.max(),4), "max_difference_vs_exported_prediction_8bit":delta}}
print(json.dumps(data, indent=2))
