#!/usr/bin/env python3
"""Offline first-order georeference audit for a single Allmaps annotation."""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

A = 6378137.0
F = 1 / 298.257223563
B = A * (1 - F)
ECC2 = F * (2 - F)
MAX_CHORD = 100_000
RANK_RATIO = 1e-8


def pair(value, label, geo=False):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{label} needs exactly two numbers")
    if any(type(t) not in (float, int) or abs(t) > 1e12 or not math.isfinite(t) for t in value):
        raise ValueError(f"{label} needs finite coordinates within ±1e12")
    x, y = value
    if geo and (abs(x) > 180 or abs(y) > 90):
        raise ValueError(f"{label} must use WGS84 longitude, latitude in degrees")
    return float(x), float(y)


def ecef(lon, lat):
    lon, lat = map(math.radians, (lon, lat))
    n = A / math.sqrt(1 - ECC2 * math.sin(lat) ** 2)
    return np.array([n * math.cos(lat) * math.cos(lon), n * math.cos(lat) * math.sin(lon),
                     n * (1 - ECC2) * math.sin(lat)])


class LocalPlane:
    """WGS84 ellipsoid to local topocentric East/North metres, zero input height."""

    def __init__(self, lon, lat):
        self.origin = pair([lon, lat], "origin", geo=True)
        self.center = ecef(*self.origin)
        l, p = map(math.radians, self.origin)
        self.east = np.array([-math.sin(l), math.cos(l), 0.])
        self.north = np.array([-math.sin(p) * math.cos(l), -math.sin(p) * math.sin(l), math.cos(p)])
        self.up = np.cross(self.east, self.north)

    def forward(self, lonlat):
        delta = ecef(*lonlat) - self.center
        if np.linalg.norm(delta) > MAX_CHORD:
            raise ValueError("control exceeds 100 km ECEF chord from --origin; choose a local map and nearby origin")
        return np.array([self.east @ delta, self.north @ delta])

    def inverse(self, en):
        if np.linalg.norm(en) > MAX_CHORD:
            return None
        # Intersect the vertical line through the metric point with the near ellipsoid surface.
        base = self.center + en[0] * self.east + en[1] * self.north
        axes = np.array([A, A, B])
        v, d = base / axes, self.up / axes
        k, q, s = d @ d, v @ d, v @ v - 1
        height = -s / (q + math.sqrt(q * q - k * s))
        xyz = base + height * self.up
        if np.linalg.norm(xyz - self.center) > MAX_CHORD:
            return None
        x, y, z = xyz
        return [math.degrees(math.atan2(y, x)), math.degrees(math.atan2(z, math.hypot(x, y) * (1 - ECC2)))]


def obj(v, label):
    if not isinstance(v, dict):
        raise ValueError(f"{label} must be an object")
    return v


def annotations(doc):
    doc = obj(doc, "document")
    items = doc.get("items") if doc.get("type") == "AnnotationPage" else [doc]
    if not isinstance(items, list) or not items:
        raise ValueError("AnnotationPage needs a nonempty items list")
    result = {}
    for idx, a in enumerate(items, 1):
        a = obj(a, f"item {idx}")
        if a.get("type") != "Annotation" or a.get("motivation") != "georeferencing":
            raise ValueError(f"item {idx} must be a georeferencing Annotation")
        ident = a.get("id", f"item-{idx}")
        if not isinstance(ident, str) or not ident or ident in result:
            raise ValueError("annotation IDs must be distinct nonempty strings")
        result[ident] = a
    return result


def controls(a):
    target = obj(a.get("target"), "target")
    source = target.get("source")
    if isinstance(source, dict):
        source = source.get("id", source.get("@id"))
    if not isinstance(source, str) or not source:
        raise ValueError("target.source needs an image identifier")
    body = obj(a.get("body"), "body")
    if any(k in block for block in (target, body, a) for k in ("resourceCrs", "crs")):
        raise ValueError("custom CRS metadata is unsupported; use image pixels and WGS84 lon/lat")
    fs = body.get("features")
    if body.get("type") != "FeatureCollection" or not isinstance(fs, list) or len(fs) < 3:
        raise ValueError("body must be a FeatureCollection with at least 3 paired controls")
    rows, positions = [], set()
    for idx, feature in enumerate(fs, 1):
        f = obj(feature, f"feature {idx}")
        props, g = obj(f.get("properties"), "properties"), obj(f.get("geometry"), "geometry")
        if f.get("type") != "Feature" or g.get("type") != "Point":
            raise ValueError(f"feature {idx} must be a GeoJSON Point")
        pixels = [k for k in ("resourceCoords", "pixelCoords") if k in props]
        if len(pixels) != 1:
            raise ValueError(f"feature {idx} needs one resourceCoords or legacy pixelCoords")
        xy = pair(props[pixels[0]], f"feature {idx} pixel")
        if xy in positions:
            raise ValueError(f"feature {idx} repeats a pixel location: resolve repeated marks before holdout")
        positions.add(xy)
        rows.append((xy, pair(g.get("coordinates"), f"feature {idx} geography", geo=True)))
    return source, rows


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def hull_position(points, query):
    pts = sorted(map(tuple, points))
    def chain(items):
        out = []
        for p in items:
            while len(out) >= 2 and cross(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
        return out
    hull = chain(pts)[:-1] + chain(reversed(pts))[:-1]
    distances = [cross(a, b, query) / math.dist(a, b) for a, b in zip(hull, hull[1:] + hull[:1])]
    tolerance = 1e-10 * max(np.ptp(points, axis=0))
    minimum = min(distances)
    return "outside" if minimum < -tolerance else "boundary" if minimum <= tolerance else "inside"


class Fit:
    def __init__(self, xy, en):
        self.mean = xy.mean(axis=0)
        centered = xy - self.mean
        self.scale = np.max(np.abs(centered)) or 1.0
        design = np.column_stack((centered / self.scale, np.ones(len(xy))))
        self.coef, _, self.rank, singular = np.linalg.lstsq(design, en, rcond=RANK_RATIO)
        self.ratio = float(singular[-1] / singular[0]) if len(singular) >= 3 else 0.0
        self.valid = self.rank == 3

    def predict(self, xy):
        return (xy - self.mean) / self.scale @ self.coef[:2] + self.coef[2]


def rms(errors):
    return float(np.sqrt(np.mean(np.square(errors)))) if errors else None


def analyze(ident, a, plane):
    source, controls_data = controls(a)
    xy = np.array([x for x, _ in controls_data])
    obs = np.array([y for _, y in controls_data])
    en = np.array([plane.forward(y) for y in obs])
    full = Fit(xy, en)
    rows, lines = [], []
    for j in range(len(xy)):
        keep = np.arange(len(xy)) != j
        fit = Fit(xy[keep], en[keep])
        row = dict(point=j + 1, pixel_x=xy[j, 0], pixel_y=xy[j, 1], longitude=obs[j, 0], latitude=obs[j, 1],
                   fit_m=None, held_m=None, delta_e_m=None, delta_n_m=None, hull="undetermined",
                   status="ok", refit_rank=int(fit.rank), singular_ratio=fit.ratio, rank=None)
        if full.valid:
            row["fit_m"] = float(np.linalg.norm(full.predict(xy[j]) - en[j]))
        if not full.valid or not fit.valid:
            row["status"] = "full_degenerate" if not full.valid else "refit_degenerate"
        else:
            pred = fit.predict(xy[j])
            delta = pred - en[j]
            row.update(held_m=float(np.linalg.norm(delta)), delta_e_m=float(delta[0]),
                       delta_n_m=float(delta[1]), hull=hull_position(xy[keep], xy[j]))
            dest = plane.inverse(pred)
            if dest is None:
                row["status"] = "prediction_beyond_local_domain"
            else:
                lines.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=[obs[j].tolist(), dest]),
                                  properties=dict(point=j + 1, held_m=row["held_m"], hull=row["hull"],
                                                  annotation=ident)))
        rows.append(row)
    rows.sort(key=lambda r: (r["held_m"] is None, -(r["held_m"] or 0), r["point"]))
    valid = [r for r in rows if r["held_m"] is not None]
    for rank, r in enumerate(valid, 1):
        r["rank"] = rank
    summary = dict(annotation=ident, image=source, selector=a["target"].get("selector"),
                   source_transformation=a["body"].get("transformation"), model="first-order affine",
                   projection=dict(method="WGS84 local topocentric East/North", origin=list(plane.origin),
                                   height_m=0, max_chord_m=MAX_CHORD),
                   controls=len(xy), full_rank=int(full.rank), full_singular_ratio=full.ratio, rank_cutoff=RANK_RATIO,
                   valid_holdouts=len(valid), fit_rmse_m=rms([r["fit_m"] for r in rows if r["fit_m"] is not None]),
                   held_rmse_m=rms([r["held_m"] for r in valid]),
                   same_subset_fit_rmse_m=rms([r["fit_m"] for r in valid]), geojson_vectors=len(lines))
    return summary, rows, dict(type="FeatureCollection", features=lines)


def export(folder, summary, rows, vectors):
    if folder.exists():
        raise ValueError(f"output already exists: {folder}")
    with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
        stage = Path(temp) / "result"
        stage.mkdir()
        for name, value in (("summary.json", summary), ("vectors.geojson", vectors)):
            (stage / name).write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf8")
        with (stage / "points.csv").open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        os.rename(stage, folder)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("annotation", type=Path)
    p.add_argument("--list", action="store_true", help="list annotation IDs before selecting a map")
    p.add_argument("--map", metavar="ID", help="select one annotation by its exact ID")
    p.add_argument("--origin", type=float, nargs=2, metavar=("LON", "LAT"), help="local WGS84 metric origin in degrees")
    p.add_argument("--out", type=Path, help="new directory for CSV, GeoJSON and JSON summary")
    args = p.parse_args()
    try:
        raw = args.annotation.read_bytes()
        items = annotations(json.loads(raw))
        if args.list:
            print("\n".join(items))
            return 0
        if args.origin is None:
            raise ValueError("supply --origin LON LAT")
        if args.map is None and len(items) != 1:
            raise ValueError("multiple maps: run --list then select exactly one with --map ID")
        ident = args.map if args.map is not None else next(iter(items))
        if ident not in items:
            raise ValueError("unknown map ID; run --list")
        result, rows, vectors = analyze(ident, items[ident], LocalPlane(*args.origin))
        result["input_sha256"] = hashlib.sha256(raw).hexdigest()
        if args.out:
            export(args.out, result, rows, vectors)
        fmt = lambda v: "n/a" if v is None else f"{v:.3f}"
        print(f"{ident}  |  {result['valid_holdouts']}/{len(rows)} usable holdouts")
        print(f"RMSE (m)  all controls {fmt(result['fit_rmse_m'])}  |  held out {fmt(result['held_rmse_m'])}")
        print("point    image x,y (px)         fit m      held m    training hull     status")
        for r in rows:
            print(f"{r['point']:>5}    {r['pixel_x']:>8.2f},{r['pixel_y']:<8.2f} {fmt(r['fit_m']):>9}"
                  f" {fmt(r['held_m']):>11}    {r['hull']:<17} {r['status']}")
        return 0 if result["valid_holdouts"] else 1
    except (ValueError, OSError, UnicodeError, np.linalg.LinAlgError) as e:
        print(f"map-holdout: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
