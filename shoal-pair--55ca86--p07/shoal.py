#!/usr/bin/env python3
"""Audit paired native BAG elevations and uncertainties, preserving source positions."""
import argparse
import csv
from contextlib import nullcontext
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

import h5py
import numpy as np
from pyproj import Transformer
from pyproj.exceptions import ProjError

from native_bag import metadata, layers, fill_values


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",encoding="utf-8")


def table(path, columns, records):
    with path.open("w",newline="",encoding="utf-8") as handle:
        writer = csv.DictWriter(handle,columns)
        writer.writeheader()
        writer.writerows(records)


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def comparison_limit(text):
    """Largest binary64 number <= the finite decimal limit typed by the user."""
    try:
        decimal = Decimal(text)
        rounded = float(decimal)
        if not decimal.is_finite() or decimal < 0 or not math.isfinite(rounded):
            raise ValueError
    except (InvalidOperation, ValueError, OverflowError):
        raise argparse.ArgumentTypeError("threshold must be finite, non-negative and fit binary64")
    if Decimal.from_float(rounded) > decimal:
        return math.nextafter(rounded, -math.inf)
    return rounded


def printable(value):
    return value if math.isfinite(value) else str(value)


def components(points):
    pending = set(points)
    for point in sorted(points):
        if point not in pending:
            continue
        pending.remove(point)
        group, stack = [], [point]
        while stack:
            r,c = stack.pop()
            group.append((r,c))
            for near in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if near in pending:
                    pending.remove(near)
                    stack.append(near)
        yield sorted(group)


def scan(group, grid, opts, refined):
    ef,uf = fill_values(group,grid)
    result = dict(layer=grid.name, rows=grid.rows, cols=grid.cols, sw_center_x=grid.x,
                  sw_center_y=grid.y, dx=grid.dx, dy=grid.dy,
                  elevation_fill=printable(ef), uncertainty_fill=printable(uf))
    fields = ("selected","both_absent","valid_elevation","paired","missing_uncertainty",
              "orphan_uncertainty","negative_uncertainty","over_threshold","zero_uncertainty")
    counts = dict.fromkeys(fields,0)
    issues = {k:{} for k in ("missing_uncertainty","orphan_uncertainty","negative_uncertainty","over_threshold")}
    extremes = {}
    x = grid.x + np.arange(grid.cols)*grid.dx
    if grid.clip:
        widths = np.minimum(x+grid.dx/2,grid.clip[2]) - np.maximum(x-grid.dx/2,grid.clip[0])
    else:
        widths = np.full(grid.cols,grid.dx)
    sums = {"effective_depth_area":[],"effective_paired_area":[]}
    for r0 in range(0, grid.rows, opts.block):
        r1 = min(grid.rows,r0+opts.block)
        z,u = grid.read(group,r0,r1)
        ys = grid.y + np.arange(r0,r1)*grid.dy
        chosen = np.ones(z.shape,dtype=bool)
        if opts.bbox:
            w,s,e,n = opts.bbox
            chosen &= (x>=w)&(x<e)
            chosen &= ((ys>=s)&(ys<n))[:,None]
        has_z = np.isfinite(z) & (z != ef) & (z != 1e6)
        has_u = np.isfinite(u) & (u != uf) & (u != 1e6) & (u != 0)
        valid_u = has_u & (u >= 0)
        depth = chosen & has_z
        pair = depth & valid_u
        masks = dict(selected=chosen,both_absent=chosen & ~has_z & ~has_u,
                     valid_elevation=depth,paired=pair,missing_uncertainty=depth & ~has_u,
                     orphan_uncertainty=chosen & ~has_z & has_u,
                     negative_uncertainty=chosen & has_u & (u < 0),
                     zero_uncertainty=depth & (u==0),
                     over_threshold=pair & (u.astype(np.float64,copy=False)>opts.threshold) if opts.threshold is not None
                     else np.zeros_like(pair))
        for key,mask in masks.items():
            counts[key] += int(mask.sum())
            if key in issues:
                for rr,cc in zip(*np.nonzero(mask)):
                    issues[key][(int(rr)+r0,int(cc))] = (printable(float(z[rr,cc])),printable(float(u[rr,cc])))
        for name,vals,mask in (("elevation",z,depth),("uncertainty",u,pair)):
            if mask.any():
                low,high = extremes.get(name,(math.inf,-math.inf))
                extremes[name] = min(low,float(vals[mask].min())), max(high,float(vals[mask].max()))
        for rr,y in enumerate(ys):
            height = grid.dy
            if grid.clip:
                height = min(y+grid.dy/2,grid.clip[3])-max(y-grid.dy/2,grid.clip[1])
            row_widths = widths
            if grid.name == "parent" and rr+r0 in refined:
                row_widths = widths.copy()
                row_widths[refined[rr+r0]] = 0
            for key,mask in (("effective_depth_area",depth),("effective_paired_area",pair)):
                sums[key].append(float(row_widths[mask[rr]].sum())*height)
    result.update(counts)
    for key in ("elevation","uncertainty"):
        result[key+"_min"], result[key+"_max"] = extremes.get(key,("",""))
    result.update({k:math.fsum(v) for k,v in sums.items()})
    return result,issues


def write_issues(grid, issues, writers, source, transform, geo_out, separator):
    nodes,regions = writers
    for kind,points in issues.items():
        for idx,members in enumerate(components(points),1):
            rid = f"{grid.name}.{kind}.{idx}"
            boxes = [grid.support(r,c) for r,c in members]
            west,south = min(b[0] for b in boxes),min(b[1] for b in boxes)
            east,north = max(b[2] for b in boxes),max(b[3] for b in boxes)
            regions.writerow([source,grid.name,kind,rid,len(members),west,south,east,north])
            for (r,c) in members:
                x,y = grid.center(r,c)
                z,u = points[(r,c)]
                nodes.writerow([source,grid.name,kind,rid,r,c,x,y,z,u])
                if transform:
                    lon,lat = transform.transform(x,y,errcheck=True)
                    feature = dict(type="Feature",geometry=dict(type="Point",coordinates=[lon,lat]),
                                   properties=dict(source=source,layer=grid.name,kind=kind,
                                                   region=rid,row=r,col=c,elevation=z,uncertainty=u))
                    geo_out.write(separator + json.dumps(feature,allow_nan=False))
                    separator = ",\n"
    return separator


def audit(opts, folder):
    with h5py.File(opts.bag) as bag:
        group = bag["BAG_root"]
        parent, meta, crs, raw = metadata(group)
        children = layers(group,parent)
        selection = [g for g in [parent,*children] if opts.layer in ("all",g.name)
                     or (opts.layer=="fine" and g.start is not None)]
        if not selection:
            raise ValueError(f"no matching layer: {opts.layer}")
        refined = {}
        for child in children:
            r,c = child.parent_rc
            refined.setdefault(r,[]).append(c)
        transform = Transformer.from_crs(crs,"OGC:CRS84",always_xy=True) if crs else None
        (folder/"metadata.xml").write_bytes(raw)
        summaries = []
        with (folder/"nodes.csv").open("w",newline="") as nodes, (folder/"regions.csv").open("w",newline="") as regs:
            nw,rw = csv.writer(nodes), csv.writer(regs)
            nw.writerow("source layer kind region row col x y elevation uncertainty".split())
            rw.writerow("source layer kind region nodes west south east north".split())
            with ((folder/"nodes.geojson").open("w") if transform else nullcontext()) as geo:
                separator = ""
                if geo:
                    geo.write('{"type":"FeatureCollection","features":[\n')
                for grid in selection:
                    stats, issues = scan(group,grid,opts,refined)
                    summaries.append(stats)
                    separator = write_issues(grid,issues,(nw,rw),opts.bag.name,transform,geo,separator)
                if geo:
                    geo.write("]}\n")
        table(folder/"layers.csv",list(summaries[0]),summaries)
        coverage = {k:math.fsum(s[k] for s in summaries) for k in ("effective_depth_area","effective_paired_area")}
        coverage["pair_fraction_of_depth_area"] = coverage["effective_paired_area"]/coverage["effective_depth_area"] if coverage["effective_depth_area"] else None
        coverage["unit"] = meta["axis_unit"] + " squared"
        coverage["policy"] = "Selected node centers, full half-spacing supports clipped to their parent cell. Any refinement suppresses its whole parent cell; holes stay empty. Totals cover selected layers only."
        report = dict(source=opts.bag.name, sha256=digest(opts.bag),metadata=meta,options=dict(
                      layer=opts.layer,bbox=opts.bbox,threshold=opts.threshold),fine_grids_available=len(children),
                      index="0-based native HDF5; row increases north, column east",coverage=coverage)
        if opts.threshold_text is not None and Decimal.from_float(opts.threshold) != Decimal(opts.threshold_text):
            report["options"]["threshold_decimal"] = opts.threshold_text
        dump(folder/"report.json",report)
        return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag",type=Path)
    parser.add_argument("--out",required=True,type=Path,help="new output directory")
    parser.add_argument("--layer",default="all",help="all | parent | fine | fine-ROW-COL")
    parser.add_argument("--block",type=int,default=64,help="native rows per read")
    parser.add_argument("--bbox",type=float,nargs=4,metavar=("W","S","E","N"),help="native CRS, half-open node-center bounds")
    parser.add_argument("--threshold",dest="threshold_text",help="flag paired uncertainty strictly above this value in metres")
    opts=parser.parse_args()
    try:
        opts.threshold = comparison_limit(opts.threshold_text) if opts.threshold_text is not None else None
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))
    if opts.block <= 0:
        parser.error("block must be positive")
    if opts.bbox:
        w,s,e,n=opts.bbox
        if not all(map(math.isfinite,opts.bbox)) or w>=e or s>=n:
            parser.error("bbox must be finite, with east > west and north > south")
    if opts.out.exists():
        parser.error("output already exists; choose a new directory")
    try:
        opts.out.parent.mkdir(parents=True,exist_ok=True)
        folder=Path(tempfile.mkdtemp(prefix=".shoal-",dir=opts.out.parent))
        try:
            report=audit(opts,folder)
            if opts.out.exists():
                raise FileExistsError(opts.out)
            folder.rename(opts.out)
        finally:
            if folder.exists():
                shutil.rmtree(folder)
    except (OSError,KeyError,ValueError,ET.ParseError,ProjError) as exc:
        parser.exit(2,f"shoal: {exc}\n")
    print(json.dumps(dict(source=report["source"],coverage=report["coverage"],output=str(opts.out)),ensure_ascii=False))

if __name__ == "__main__":
    main()
