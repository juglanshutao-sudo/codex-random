#!/usr/bin/python3
"""Account for categorical raster transitions and missing coverage on the same grid."""
import argparse
import csv
import json
import math
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from osgeo import gdal, osr

gdal.UseExceptions()
COVERAGE = ("neither", "before_only", "after_only", "paired")


@dataclass
class Total:
    pixels: int = 0
    area: float = 0.0

    def add(self, pixels, area):
        self.pixels += int(pixels)
        self.area += float(area)


def grid(ds):
    if ds.RasterCount != 1:
        raise ValueError("expected exactly one categorical band")
    transform = ds.GetGeoTransform(can_return_null=True)
    srs = ds.GetSpatialRef()
    if transform is None or not all(map(math.isfinite, transform)) or not srs:
        raise ValueError("missing CRS or finite affine geotransform")
    if gdal.InvGeoTransform(transform) is None:
        raise ValueError("non-invertible affine transform")
    return transform, srs


def compare_grids(a, b):
    ta, sa = grid(a)
    tb, sb = grid(b)
    w, h = a.RasterXSize, a.RasterYSize
    if (w, h) != (b.RasterXSize, b.RasterYSize) or not sa.IsSame(sb):
        raise ValueError("dimensions or coordinate reference systems differ")
    # Test differences of transforms in pixel space without subtracting huge map coordinates.
    inverse_basis = np.linalg.inv([[ta[1], ta[2]], [ta[4], ta[5]]])
    dt = np.subtract(tb, ta)
    for x, y in ((0, 0), (w, 0), (0, h), (w, h)):
        error = inverse_basis @ [dt[0]+x*dt[1]+y*dt[2], dt[3]+x*dt[4]+y*dt[5]]
        if np.max(np.abs(error)) > 1e-7:
            raise ValueError("grid alignment differs by over 1e-7 pixels; align before comparing")
    return ta, sa


def area_weights(t, srs, height, width):
    """Return a broadcast grid of map-plane or ellipsoidal cell areas in m²."""
    if srs.IsProjected():
        area = abs(t[1]*t[5]-t[2]*t[4])*srs.GetLinearUnits()**2
        if not math.isfinite(area) or area <= 0:
            raise ValueError("invalid projected area")
        return np.broadcast_to(area, (height, width)), "projected_map_plane"
    if not srs.IsGeographic() or srs.GetAxesCount() != 2:
        raise ValueError("expected a two-dimensional geographic or projected CRS")
    mapping = srs.GetDataAxisToSRSAxisMapping()
    if sorted(abs(axis) for axis in mapping) != [1, 2]:
        raise ValueError("ambiguous geographic axis mapping")
    data_axes = [srs.GetAxisOrientation(None, abs(axis)-1) for axis in mapping]
    latitude = [axis in (osr.OAO_North, osr.OAO_South) for axis in data_axes]
    longitude = [axis in (osr.OAO_East, osr.OAO_West) for axis in data_axes]
    if sum(latitude) != 1 or sum(longitude) != 1:
        raise ValueError("geographic axes must identify latitude and longitude")
    components = (t[:3], t[3:])
    lat, lon = components[latitude.index(True)], components[longitude.index(True)]
    if (lat[1] and lat[2]) or (lon[1] and lon[2]):
        raise ValueError("geographic grid must be aligned to parallels and meridians")
    lat_by_row = lat[2] != 0
    lat_step, lon_step = (lat[2], lon[1]) if lat_by_row else (lat[1], lon[2])
    lat_n, lon_n = (height, width) if lat_by_row else (width, height)
    rad = srs.GetAngularUnits()
    if abs(lon_step)*rad*lon_n > math.tau+1e-12:
        raise ValueError("grid wraps more than once around the globe")
    edges = (lat[0] + np.arange(lat_n+1)*lat_step)*rad
    if np.max(np.abs(edges)) > math.pi/2+1e-12:
        raise ValueError("latitude grid extends beyond the poles")
    edges = np.clip(edges, -math.pi/2, math.pi/2)
    a = srs.GetSemiMajor()
    invf = srs.GetInvFlattening()
    f = 1/invf if invf else 0
    e2 = f*(2-f)
    if a <= 0 or not 0 <= e2 < 1:
        raise ValueError("unsupported ellipsoid")
    # Integrate a²(1-e²)/(1-e²u²)² in u=sin(latitude).
    # The difference identities preserve precision on tiny near-polar cells.
    u, v = np.sin(edges[:-1]), np.sin(edges[1:])
    du = 2*np.cos((edges[:-1]+edges[1:])/2)*np.sin(np.diff(edges)/2)
    if e2:
        e = math.sqrt(e2)
        diff = du*(1+e2*u*v)/((1-e2*u*u)*(1-e2*v*v))
        diff += np.arctanh(e*du/(1-e2*u*v))/e
        integral = 0.5*(1-e2)*a*a*diff
    else:
        integral = a*a*du
    weights = np.abs(lon_step*rad*integral)
    if not np.all(np.isfinite(weights) & (weights > 0)):
        raise ValueError("invalid geographic cell area")
    vector = weights[:, None] if lat_by_row else weights[None, :]
    return np.broadcast_to(vector, (height, width)), "ellipsoidal_parallel_meridian"


def read_window(band, window):
    values = band.ReadAsArray(*window)
    if values.dtype.kind not in "iu":
        raise ValueError("categorical rasters must have integer samples")
    valid = band.GetMaskBand().ReadAsArray(*window) != 0
    # Explicit .msk or alpha mask can take precedence over the GDAL nodata mask.
    if band.DataType == gdal.GDT_UInt64:
        missing = band.GetNoDataValueAsUInt64()
    elif band.DataType == gdal.GDT_Int64:
        missing = band.GetNoDataValueAsInt64()
    else:
        missing = band.GetNoDataValue()
    if missing is not None:
        valid &= values != missing
    return values, valid


def tally_groups(keys, indices, areas, x, y, nx):
    """Group selected pixels once and locate the first matching cell in this tile."""
    unique, first, inverse, counts = np.unique(keys, return_index=True, return_inverse=True,
                                              return_counts=True)
    mass = np.bincount(inverse.ravel(), weights=areas.flat[indices])
    for key, i, n, area in zip(unique, indices[first], counts, mass):
        yield key, n, area, (y+int(i)//nx, x+int(i)%nx)


def account(ds1, ds2, tile=512):
    t, srs = compare_grids(ds1, ds2)
    h, w = ds1.RasterYSize, ds1.RasterXSize
    area_grid, measure = area_weights(t, srs, h, w)
    bands = [ds.GetRasterBand(1) for ds in (ds1, ds2)]
    masks = [Total() for _ in COVERAGE]
    totals = defaultdict(Total)
    witnesses = {}
    unpaired = defaultdict(Total)
    unpaired_witnesses = {}
    for y in range(0, h, tile):
        ny = min(tile, h-y)
        for x in range(0, w, tile):
            nx = min(tile, w-x)
            (before, va), (after, vb) = [read_window(b, (x, y, nx, ny)) for b in bands]
            areas = area_grid[y:y+ny, x:x+nx]
            flags = va.astype('u1') + 2*vb.astype('u1')
            counts = np.bincount(flags.ravel(), minlength=4)
            sums = np.bincount(flags.ravel(), weights=areas.ravel(), minlength=4)
            for k in range(4):
                masks[k].add(counts[k], sums[k])
            for code, values in ((1,before), (2,after)):
                one = np.flatnonzero(flags == code)
                if not len(one):
                    continue
                for label, n, area, cell in tally_groups(values.flat[one], one, areas, x, y, nx):
                    key = COVERAGE[code], int(label)
                    unpaired[key].add(n, area)
                    unpaired_witnesses[key] = min(cell, unpaired_witnesses.get(key,cell))
            indices = np.flatnonzero(flags == 3)
            if not len(indices):
                continue
            pairs = np.empty(len(indices), dtype=[("a", before.dtype), ("b", after.dtype)])
            pairs["a"], pairs["b"] = before.flat[indices], after.flat[indices]
            for key, n, area, cell in tally_groups(pairs, indices, areas, x, y, nx):
                pair = int(key["a"]), int(key["b"])
                totals[pair].add(n, area)
                witnesses[pair] = min(cell, witnesses.get(pair, cell))
    return totals, witnesses, masks, measure, unpaired, unpaired_witnesses


def table(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields.split())
        writer.writerows(rows)


def write_reports(folder, ds1, ds2, tile):
    totals, witnesses, masks, measure, unpaired, unpaired_witnesses = account(ds1, ds2, tile)
    transitions = []
    balance = defaultdict(lambda: [Total(), Total(), Total()])
    for (a, b), t in sorted(totals.items()):
        transitions.append((a, b, t.pixels, t.area, *witnesses[a,b]))
        if a == b:
            balance[a][0].add(t.pixels, t.area)
        else:
            balance[a][1].add(t.pixels, t.area)
            balance[b][2].add(t.pixels, t.area)
    table(folder/"transitions.csv", "before after pixels area_m2 witness_row witness_col", transitions)
    rows = []
    for code, (stable, loss, gain) in sorted(balance.items()):
        rows.append((code, stable.area, loss.area, gain.area, gain.area-loss.area,
                     stable.area+loss.area, stable.area+gain.area))
    table(folder/"balance.csv", "class stable_m2 loss_m2 gain_m2 net_m2 before_m2 after_m2", rows)
    table(folder/"unpaired.csv", "coverage class pixels area_m2 witness_row witness_col",
          ((side, label, value.pixels, value.area, *unpaired_witnesses[side,label])
           for (side,label),value in sorted(unpaired.items())))
    meta = dict(schema=2, before=Path(ds1.GetDescription()).name, after=Path(ds2.GetDescription()).name,
                size=[ds1.RasterXSize, ds1.RasterYSize], geotransform=ds1.GetGeoTransform(),
                crs_wkt=ds1.GetProjection(), axis_mapping=ds1.GetSpatialRef().GetDataAxisToSRSAxisMapping(),
                area_method=measure, gdal=gdal.VersionInfo("RELEASE_NAME"),
                coverage={name:dict(pixels=value.pixels, area_m2=value.area)
                          for name, value in zip(COVERAGE, masks)},
                changed_pixels=sum(t.pixels for (a,b),t in totals.items() if a!=b),
                observed_pairs=len(totals))
    (folder/"audit.json").write_text(json.dumps(meta, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    return meta


def run(args):
    target = Path(args.out)
    if target.exists():
        raise ValueError(f"output path exists: {target}")
    a, b = [gdal.Open(str(path), gdal.GA_ReadOnly) for path in (args.before, args.after)]
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp)/"report"
        staged.mkdir()
        meta = write_reports(staged, a, b, args.tile)
        staged.rename(target)
    print(f"{target}: {meta['coverage']['paired']['pixels']} paired pixels, "
          f"{meta['changed_pixels']} different labels, {meta['observed_pairs']} observed pairs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("out", help="new report directory (existing results are preserved)")
    parser.add_argument("--tile", type=int, default=512, help="tile edge in pixels [1, 2048]")
    args = parser.parse_args()
    if not 1 <= args.tile <= 2048:
        parser.error("--tile must be between 1 and 2048")
    try:
        run(args)
    except (OSError, ValueError, RuntimeError, np.linalg.LinAlgError) as exc:
        sys.exit(f"cover ledger: {exc}")
