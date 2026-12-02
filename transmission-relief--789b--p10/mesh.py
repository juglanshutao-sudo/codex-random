"""Tessellated flat back, sampled relief, and a closed perimeter."""
import struct

import numpy as np


def write_plate(path, heights, width, height):
    rows, cols = heights.shape
    y, x = np.meshgrid(np.linspace(0, height, rows), np.linspace(0, width, cols), indexing="ij")
    top = np.stack([x, y, heights], axis=-1).reshape(-1, 3)
    base = top.copy()
    base[:, 2] = 0
    vertices = np.vstack([top, base]).astype("<f4")
    grid = np.arange(rows*cols).reshape(rows, cols)
    a, b, c, d = (g.ravel() for g in (grid[:-1,:-1], grid[:-1,1:], grid[1:,1:], grid[1:,:-1]))
    front = np.vstack([np.column_stack([a,b,c]), np.column_stack([a,c,d])])
    k = rows * cols
    rim = np.concatenate([grid[0,:-1],grid[:-1,-1],grid[-1,:0:-1],grid[:0:-1,0]])
    next_rim = np.roll(rim,-1)
    faces = np.vstack([front, front[:,::-1]+k, np.column_stack([rim+k,next_rim+k,next_rim]),
                       np.column_stack([rim+k,next_rim,rim])])
    triangles = vertices[faces]
    normals = np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0])
    lengths = np.linalg.norm(normals,axis=1)
    if not (lengths > 0).all():
        raise ValueError("dimensions collapse at STL float32 precision")
    dtype = np.dtype([("normal","<f4",(3,)),("points","<f4",(3,3)),("attr","<u2")])
    records = np.zeros(len(faces),dtype=dtype)
    records["normal"] = normals / lengths[:,None]
    records["points"] = triangles
    with path.open("wb") as stream:
        stream.write(b"Transmission Relief | coordinates mm".ljust(80,b" "))
        stream.write(struct.pack("<I",len(records)))
        stream.write(records.tobytes())
