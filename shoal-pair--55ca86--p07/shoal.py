#!/usr/bin/env python3
"""Audit paired native BAG elevations and uncertainties, preserving source positions."""
import argparse
import csv
from contextlib import ExitStack
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import shutil
from sqlite3 import Error as SQLiteError
import sys
import tempfile
import xml.etree.ElementTree as ET

import h5py
import numpy as np
from pyproj import Transformer
from pyproj.exceptions import ProjError

from native_bag import metadata, layers, fill_values
from region_stream import KINDS, RegionStore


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


class AreaSum:
    """Keep non-overlapping rounding residuals instead of retaining every row total."""

    def __init__(self):
        self.parts = []

    def add(self, value):
        stop = 0
        for part in self.parts:
            if abs(value) < abs(part):
                value, part = part, value
            total = value + part
            residual = part - (total - value)
            if residual:
                self.parts[stop] = residual
                stop += 1
            value = total
        self.parts[stop:] = [value]


def scan(group, grid, opts, refined, store):
    ef,uf = fill_values(group,grid)
    result = dict(layer=grid.name, rows=grid.rows, cols=grid.cols, sw_center_x=grid.x,
                  sw_center_y=grid.y, dx=grid.dx, dy=grid.dy,
                  elevation_fill=printable(ef), uncertainty_fill=printable(uf))
    fields = ("selected","both_absent","valid_elevation","paired","missing_uncertainty",
              "orphan_uncertainty","negative_uncertainty","over_threshold","zero_uncertainty")
    counts = dict.fromkeys(fields,0)
    extremes = {}
    x = grid.x + np.arange(grid.cols)*grid.dx
    if grid.clip:
        widths = np.minimum(x+grid.dx/2,grid.clip[2]) - np.maximum(x-grid.dx/2,grid.clip[0])
    else:
        widths = np.full(grid.cols,grid.dx)
    sums = {"effective_depth_area":AreaSum(),"effective_paired_area":AreaSum()}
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
        for kind,key in enumerate(KINDS):
            for offset,row in enumerate(masks[key]):
                store.feed(kind,r0+offset,row)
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
                sums[key].add(float(row_widths[mask[rr]].sum())*height)
    result.update(counts)
    for key in ("elevation","uncertainty"):
        result[key+"_min"], result[key+"_max"] = extremes.get(key,("",""))
    result.update({k:math.fsum(v.parts) for k,v in sums.items()})
    return result


def write_issues(grid, store, group, outputs, opts, transform, separator):
    nodes, regions, runs, geo = outputs
    indices = [0]*len(KINDS)
    source = opts.bag.name
    cached_start = -1
    values = None
    for kind_index, seed, count, bottom, left, top, right in store.summarize():
        kind = KINDS[kind_index]
        indices[kind_index] += 1
        rid = f"{grid.name}.{kind}.{indices[kind_index]}"
        west,south,_,_ = grid.support(bottom,left)
        _,_,east,north = grid.support(top,right)
        region = [source,grid.name,kind,rid,count,west,south,east,north]
        if opts.detail != "full":
            region.extend([*divmod(seed,grid.cols),bottom,left,top,right])
        regions.writerow(region)
        if opts.detail == "regions":
            continue
        for row,lo,hi in store.members(kind_index,seed):
            if runs:
                runs.writerow([source,grid.name,kind,rid,row,lo,hi])
                continue
            start = (row//opts.block)*opts.block
            if cached_start != start:
                values = grid.read(group,start,min(start+opts.block,grid.rows))
                cached_start = start
            z, u = values[0][row-start], values[1][row-start]
            for col in range(lo,hi):
                x,y = grid.center(row,col)
                elev,uncert = printable(float(z[col])),printable(float(u[col]))
                nodes.writerow([source,grid.name,kind,rid,row,col,x,y,elev,uncert])
                if geo:
                    lon,lat = transform.transform(x,y,errcheck=True)
                    feature = dict(type="Feature",geometry=dict(type="Point",coordinates=[lon,lat]),
                                   properties=dict(source=source,layer=grid.name,kind=kind,
                                                   region=rid,row=row,col=col,elevation=elev,uncertainty=uncert))
                    geo.write(separator + json.dumps(feature,allow_nan=False))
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
        with ExitStack() as files:
            def writer(name, header):
                handle = files.enter_context((folder/name).open("w",newline="",encoding="utf-8"))
                result = csv.writer(handle)
                result.writerow(header.split())
                return result

            region_fields = "source layer kind region nodes west south east north"
            if opts.detail != "full":
                region_fields += " seed_row seed_col row_min col_min row_max col_max"
            regs = writer("regions.csv",region_fields)
            nodes = writer("nodes.csv","source layer kind region row col x y elevation uncertainty") if opts.detail=="full" else None
            runs = writer("runs.csv","source layer kind region row col_start col_stop") if opts.detail=="runs" else None
            geo = None
            if transform and opts.detail == "full":
                geo = files.enter_context((folder/"nodes.geojson").open("w",encoding="utf-8"))
                geo.write('{"type":"FeatureCollection","features":[\n')
            separator = ""
            for grid in selection:
                with RegionStore(folder,grid.cols,opts.detail) as store:
                    summaries.append(scan(group,grid,opts,refined,store))
                    separator = write_issues(grid,store,group,(nodes,regs,runs,geo),opts,transform,separator)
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
        if opts.detail != "full":
            report["options"]["detail"] = opts.detail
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
    parser.add_argument("--detail",choices=("full","regions","runs"),default="full",
                        help="full point CSV/GeoJSON; regions for compact counts and bounds; runs for exact row spans")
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
    except (OSError,KeyError,ValueError,ET.ParseError,ProjError,SQLiteError) as exc:
        parser.exit(2,f"shoal: {exc}\n")
    print(json.dumps(dict(source=report["source"],coverage=report["coverage"],output=str(opts.out)),ensure_ascii=False))

if __name__ == "__main__":
    main()
