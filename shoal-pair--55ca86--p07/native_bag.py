"""Decode horizontal geometry and native HDF5 BAG 1.x grids."""
from dataclasses import dataclass
import math
import xml.etree.ElementTree as ET

import h5py
import numpy as np
from pyproj import CRS
from pyproj.exceptions import CRSError


def content(node):
    return "".join(node.itertext()).strip() if node is not None else ""


def metadata(group):
    raw = group["metadata"][()].tobytes().rstrip(b"\0")
    root = ET.fromstring(raw)
    grid = root.find(".//{*}MD_Georectified")
    if grid is None:
        raise ValueError("missing ISO MD_Georectified geometry")
    if content(grid.find(".//{*}pointInPixel")).lower() not in ("", "center"):
        raise ValueError("only point-centered BAG grids are supported")
    dims = {}
    for axis in grid.findall(".//{*}MD_Dimension"):
        name = content(axis.find("{*}dimensionName")).lower()
        dims[name] = (int(content(axis.find("{*}dimensionSize"))),
                      float(content(axis.find("{*}resolution"))))
    corners = grid.find(".//{*}coordinates")
    if corners is None or set(dims) != {"row", "column"}:
        raise ValueError("missing GML corner coordinates or row/column geometry")
    if corners.get("decimal", ".") != ".":
        raise ValueError("unsupported GML decimal separator")
    separator = corners.get("ts", " ")
    xy = [tuple(map(float, s.split(corners.get("cs", ",")))) for s in
          content(corners).split(separator if separator.strip() else None) if s]
    if len(xy) != 2 or any(len(p) != 2 for p in xy):
        raise ValueError("expected southwest and northeast coordinate pairs")
    (x, y), (ne_x, ne_y) = xy
    nr, dy = dims["row"]
    nc, dx = dims["column"]
    if (nr, nc) != group["elevation"].shape or group["uncertainty"].shape != (nr, nc):
        raise ValueError("XML / elevation / uncertainty dimensions differ")
    if not all(map(math.isfinite, [x, y, ne_x, ne_y, dx, dy])) or min(dx, dy, nr, nc) <= 0:
        raise ValueError("invalid native grid geometry")
    warnings = []
    error = [ne_x - (x + (nc - 1)*dx), ne_y - (y + (nr - 1)*dy)]
    if any(abs(e) > max(1e-5, step*1e-5) for e, step in zip(error, (dx,dy))):
        warnings.append("Northeast XML corner disagrees with dimensions and spacing. Using southwest center and grid spacing.")
    refs = [content(n.find(".//{*}code")) for n in root.findall(".//{*}referenceSystemInfo")]
    horizontal = None
    for ref in refs:
        try:
            candidate = CRS.from_user_input(ref)
            if candidate.is_projected or candidate.is_geographic:
                horizontal = candidate
                break
        except CRSError:
            continue
    if horizontal is None:
        warnings.append("No identifiable horizontal CRS. WGS84 output unavailable.")
    info = dict(file_identifier=content(root.find(".//{*}fileIdentifier")),
                survey=content(root.find(".//{*}abstract")),
                references=refs, vertical_reference=next((s for s in refs if s.startswith(("VERT_CS", "VERTCRS"))), None),
                vertical_unit="metre (BAG elevation/uncertainty convention)",
                uncertainty_type=content(root.find(".//{*}verticalUncertaintyType")),
                use_constraints=[content(n) for tag in ("otherConstraints","useLimitation")
                                 for n in root.findall(".//{*}"+tag)],
                horizontal_crs=horizontal.name if horizontal else None,
                axis_unit=horizontal.axis_info[0].unit_name if horizontal and horizontal.axis_info else "unknown",
                xml_northeast_center_discrepancy=error, warnings=warnings)
    return Grid("parent", nr, nc, x, y, dx, dy), info, horizontal, raw


@dataclass(frozen=True)
class Grid:
    name: str
    rows: int
    cols: int
    x: float  # southwest node center
    y: float
    dx: float
    dy: float
    start: int | None = None
    parent_rc: tuple | None = None
    clip: tuple | None = None

    def read(self, group, r0, r1):
        if self.start is None:
            return group["elevation"][r0:r1], group["uncertainty"][r0:r1]
        lo, hi = self.start + r0*self.cols, self.start + r1*self.cols
        rows = group["varres_refinements"][0, lo:hi].reshape(-1, self.cols)
        return rows["depth"], rows["depth_uncrt"]

    def center(self, row, col):
        return self.x + col*self.dx, self.y + row*self.dy

    def support(self, row, col):
        x, y = self.center(row, col)
        x0, y0, x1, y1 = x-self.dx/2, y-self.dy/2, x+self.dx/2, y+self.dy/2
        if self.clip is not None:
            w,s,e,n = self.clip
            return max(w,x0), max(s,y0), min(e,x1), min(n,y1)
        return x0,y0,x1,y1


def layers(group, parent):
    present = [name in group for name in ("varres_metadata","varres_refinements")]
    if not any(present):
        return []
    if not all(present):
        raise ValueError("incomplete VR extension (metadata/refinements)")
    meta, data = group["varres_metadata"], group["varres_refinements"]
    if meta.shape != (parent.rows,parent.cols) or data.ndim != 2 or data.shape[0] != 1:
        raise ValueError("inconsistent VR extension dimensions")
    children = []
    spans = []
    for r in range(parent.rows):
        row = meta[r]
        for c in np.flatnonzero(row["index"] != 0xffffffff):
            c = int(c)
            m = row[c]
            nr, nc = int(m["dimensions_y"]), int(m["dimensions_x"])
            start = int(m["index"])
            dx, dy = float(m["resolution_x"]), float(m["resolution_y"])
            ox, oy = float(m["sw_corner_x"]), float(m["sw_corner_y"])
            if min(nr,nc,dx,dy,ox,oy) <= 0 or not all(map(math.isfinite,(dx,dy,ox,oy))):
                raise ValueError(f"invalid geometry at parent {r},{c}")
            if start+nr*nc > data.shape[1]:
                raise ValueError(f"refinement slice past end at parent {r},{c}")
            clip = parent.support(r,c)
            if (ox+(nc-1)*dx > parent.dx*(1+1e-6) or
                oy+(nr-1)*dy > parent.dy*(1+1e-6)):
                raise ValueError(f"refinement centers exceed parent {r},{c}")
            children.append(Grid(f"fine-{r}-{c}",nr,nc,clip[0]+ox,clip[1]+oy,
                                 dx,dy,start,(r,c),clip))
            spans.append((start,start+nr*nc))
    spans.sort()
    if any(end > nxt for (_,end),(nxt,_) in zip(spans,spans[1:])):
        raise ValueError("overlapping VR refinement storage intervals")
    return children


def fill_values(group, grid):
    if grid.start is None:
        ds = [group["elevation"],group["uncertainty"]]
        fields = [None,None]
    else:
        ds = [group["varres_refinements"]]*2
        fields = ["depth","depth_uncrt"]
    result = []
    for dataset,key in zip(ds,fields):
        if dataset.id.get_create_plist().fill_value_defined() != h5py.h5d.FILL_VALUE_USER_DEFINED:
            raise ValueError(f"no explicit HDF5 fill for {dataset.name}")
        fill = dataset.fillvalue
        result.append(float(fill if key is None else fill[key]))
    return result
