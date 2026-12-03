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
from urllib.parse import urlsplit
from xml.etree import ElementTree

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


def image_service(target):
    """Return a declared IIIF service URI, its major version, and image dimensions."""
    source = target["source"]
    source = source if isinstance(source, dict) else {}
    candidates = [source]
    for container in (source, target):
        services = container.get("service", [])
        candidates.extend(services if isinstance(services, list) else [services])
    url = version = None
    for service in candidates:
        if not isinstance(service, dict):
            continue
        kind = service.get("type", service.get("@type"))
        ident = service.get("id", service.get("@id"))
        if kind not in ("ImageService2", "ImageService3") or not isinstance(ident, str):
            continue
        try:
            parts = urlsplit(ident)
            safe_url = (parts.scheme in ("https", "http") and parts.hostname and not parts.username
                        and not parts.password and not parts.query and not parts.fragment)
        except ValueError:
            continue
        if safe_url:
            url, version = ident.rstrip("/"), int(kind[-1])
            break
    size = None
    if all(type(source.get(k)) is int and source[k] > 0 for k in ("width", "height")):
        size = (source["width"], source["height"])
    selector = target.get("selector")
    if size is None and isinstance(selector, dict) and selector.get("type") == "SvgSelector":
        value = selector.get("value")
        if isinstance(value, str):
            try:
                svg = ElementTree.fromstring(value)
                if svg.tag in ("svg", "{http://www.w3.org/2000/svg}svg"):
                    w, h = int(svg.attrib["width"]), int(svg.attrib["height"])
                    if w > 0 and h > 0:
                        size = (w, h)
            except (ElementTree.ParseError, KeyError, ValueError):
                pass
    return url, version, size


def crop_link(service, xy):
    url, version, size = service
    result = dict(crop_status="no_image_service", crop_region=None, mark_in_crop_x=None,
                  mark_in_crop_y=None, crop_url=None)
    if url is None:
        return result
    if size is None:
        result["crop_status"] = "no_image_size"
        return result
    x, y = xy
    width, height = size
    if not (0 <= x < width and 0 <= y < height):
        result["crop_status"] = "outside_image"
        return result
    cx, cy = math.floor(x), math.floor(y)
    left, top = max(0, cx - 150), max(0, cy - 150)
    w, h = min(width, cx + 151) - left, min(height, cy + 151) - top
    region = f"{left},{top},{w},{h}"
    size_arg = "full" if version == 2 else "max"
    return dict(crop_status="ready", crop_region=region, mark_in_crop_x=x-left, mark_in_crop_y=y-top,
                crop_url=f"{url}/{region}/{size_arg}/0/default.jpg")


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
        if len(xy) == 0:
            self.rank, self.ratio, self.valid = 0, 0., False
            return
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


def vector_geometry(start, end):
    """Encode a local directed error vector with RFC 7946 antimeridian cuts."""
    x0, y0 = start
    x1, y1 = end
    if abs(x0 - x1) <= 180:
        return dict(type="LineString", coordinates=[start, end])
    # Endpoints on the cut can be represented on the neighboring side directly.
    if abs(x0) == 180:
        return dict(type="LineString", coordinates=[[-x0, y0], end])
    if abs(x1) == 180:
        return dict(type="LineString", coordinates=[start, [-x1, y1]])
    seam = math.copysign(180., x0)
    unwrapped_end = x1 + 2 * seam
    fraction = (seam - x0) / (unwrapped_end - x0)
    lat = y0 + fraction * (y1 - y0)
    return dict(type="MultiLineString", coordinates=[[start, [seam, lat]], [[-seam, lat], end]])


def analyze(ident, a, plane, radius_px=None):
    if radius_px is not None and (not math.isfinite(radius_px) or radius_px <= 0):
        raise ValueError("--neighbor-radius-px must be finite and positive")
    source, controls_data = controls(a)
    xy = np.array([x for x, _ in controls_data])
    obs = np.array([y for _, y in controls_data])
    en = np.array([plane.forward(y) for y in obs])
    full = Fit(xy, en)
    service = image_service(a["target"])
    rows, lines = [], []
    for j in range(len(xy)):
        if radius_px is None:
            keep = np.arange(len(xy)) != j
        else:
            distances = np.hypot(xy[:, 0] - xy[j, 0], xy[:, 1] - xy[j, 1])
            keep = distances > radius_px
        fit = Fit(xy[keep], en[keep])
        row = dict(point=j + 1, pixel_x=xy[j, 0], pixel_y=xy[j, 1], longitude=obs[j, 0], latitude=obs[j, 1],
                   fit_m=None, held_m=None, delta_e_m=None, delta_n_m=None, hull="undetermined",
                   status="ok", refit_rank=int(fit.rank), singular_ratio=fit.ratio, rank=None)
        row.update(crop_link(service, xy[j]))
        if radius_px is not None:
            members = (np.flatnonzero(~keep) + 1).tolist()
            row.update(withheld_points=" ".join(map(str, members)), training_count=int(keep.sum()))
        if full.valid:
            row["fit_m"] = float(np.linalg.norm(full.predict(xy[j]) - en[j]))
        if not full.valid or not fit.valid:
            row["status"] = "full_degenerate" if not full.valid else "refit_degenerate"
            if radius_px is not None and keep.sum() < 3:
                row["status"] = "insufficient_training"
        else:
            pred = fit.predict(xy[j])
            delta = pred - en[j]
            row.update(held_m=float(np.linalg.norm(delta)), delta_e_m=float(delta[0]),
                       delta_n_m=float(delta[1]), hull=hull_position(xy[keep], xy[j]))
            dest = plane.inverse(pred)
            if dest is None:
                row["status"] = "prediction_beyond_local_domain"
            else:
                properties = dict(point=j + 1, held_m=row["held_m"], hull=row["hull"], annotation=ident,
                                  crop_url=row["crop_url"])
                if radius_px is not None:
                    properties.update(withheld_points=members, radius_px=radius_px)
                lines.append(dict(type="Feature", geometry=vector_geometry(obs[j].tolist(), dest),
                                  properties=properties))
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
    if radius_px is not None:
        summary["radius_px"] = radius_px
    return summary, rows, dict(type="FeatureCollection", features=lines)


def export(folder, summary, rows, vectors, neighborhood=None):
    if folder.exists():
        raise ValueError(f"output already exists: {folder}")
    with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
        stage = Path(temp) / "result"
        stage.mkdir()
        json_files = {"summary.json": summary, "vectors.geojson": vectors}
        tables = {"points.csv": rows}
        if neighborhood is not None:
            _, group_rows, group_vectors = neighborhood
            tables["neighborhood.csv"] = group_rows
            json_files["neighborhood.geojson"] = group_vectors
        for name, value in json_files.items():
            (stage / name).write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf8")
        for name, table in tables.items():
            with (stage / name).open("w", encoding="utf8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(table[0]))
                writer.writeheader()
                writer.writerows(table)
        os.rename(stage, folder)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("annotation", type=Path)
    p.add_argument("--list", action="store_true", help="list annotation IDs before selecting a map")
    p.add_argument("--map", metavar="ID", help="select one annotation by its exact ID")
    p.add_argument("--origin", type=float, nargs=2, metavar=("LON", "LAT"), help="local WGS84 metric origin in degrees")
    p.add_argument("--neighbor-radius-px", type=float, metavar="PIXELS",
                   help="also withhold all image controls within this pixel radius of each tested mark")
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
        plane = LocalPlane(*args.origin)
        result, rows, vectors = analyze(ident, items[ident], plane)
        neighborhood = None
        if args.neighbor_radius_px is not None:
            neighborhood = analyze(ident, items[ident], plane, args.neighbor_radius_px)
            group = neighborhood[0]
            result["neighborhood"] = dict(radius_px=group["radius_px"], valid_anchors=group["valid_holdouts"],
                                          total_anchors=group["controls"], anchor_rmse_m=group["held_rmse_m"],
                                          geojson_vectors=group["geojson_vectors"])
        result["input_sha256"] = hashlib.sha256(raw).hexdigest()
        if args.out:
            export(args.out, result, rows, vectors, neighborhood)
        fmt = lambda v: "n/a" if v is None else f"{v:.3f}"
        print(f"{ident}  |  {result['valid_holdouts']}/{len(rows)} usable holdouts")
        print(f"RMSE (m)  all controls {fmt(result['fit_rmse_m'])}  |  held out {fmt(result['held_rmse_m'])}")
        print("point    image x,y (px)         fit m      held m    training hull     status")
        for r in rows:
            print(f"{r['point']:>5}    {r['pixel_x']:>8.2f},{r['pixel_y']:<8.2f} {fmt(r['fit_m']):>9}"
                  f" {fmt(r['held_m']):>11}    {r['hull']:<17} {r['status']}")
        if neighborhood is not None:
            print(f"Neighborhood radius {args.neighbor_radius_px:g} px  |  "
                  f"{group['valid_holdouts']}/{len(rows)} usable anchors")
            print("point     held m    training hull     withheld point IDs    status")
            for r in neighborhood[1]:
                print(f"{r['point']:>5} {fmt(r['held_m']):>10}    {r['hull']:<17}"
                      f" {r['withheld_points']:<20}  {r['status']}")
        return 0 if result["valid_holdouts"] else 1
    except (ValueError, OSError, UnicodeError, np.linalg.LinAlgError) as e:
        print(f"map-holdout: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
