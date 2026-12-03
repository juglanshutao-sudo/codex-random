"""Depth Seams v1. All RGB values are scene-linear Rec.709, premultiplied unless named color."""
from __future__ import annotations

import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

FORMAT = "depth-seams/1"
EMPTY = (0.0, 0.0, 0.0, 0.0)


def finite(x, label):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError(f"{label} must be a finite number")
    return float(x)


def source_id(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("id must be a nonempty string")
    return value


def rgba_value(value):
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError("rgba needs four premultiplied linear components")
    r, g, b, a = (finite(v, "rgba component") for v in value)
    if not 0 <= a <= 1 or min(r, g, b) < 0 or (a == 0 and max(r, g, b) > 0):
        raise ValueError("alpha must be in [0,1], RGB nonnegative, and zero at alpha=0")
    return (r, g, b, a)


def normalize(raw):
    if not isinstance(raw, dict):
        raise ValueError("sample must be an object")
    z = finite(raw.get("z"), "z")
    kind = raw.get("kind")
    if kind == "surface":
        order = raw.get("order", 0)
        if type(order) != int:
            raise ValueError("surface order must be an integer")
        return dict(kind=kind, z=z, id=source_id(raw.get("id")), order=order,
                    rgba=list(rgba_value(raw.get("rgba"))))
    if kind != "volume":
        raise ValueError("sample kind must be surface or volume")
    back = finite(raw.get("back"), "back")
    if back <= z or not math.isfinite(back - z):
        raise ValueError("volume requires z < back with finite thickness")
    if "media" in raw:
        if "rgba" in raw or "id" in raw:
            raise ValueError("volume uses either media or id/rgba")
        parts = raw["media"]
        if not isinstance(parts, list) or not parts:
            raise ValueError("media must be a nonempty array")
        media = []
        for part in parts:
            if not isinstance(part, dict):
                raise ValueError("media item must be an object")
            tau = finite(part.get("tau"), "tau")
            color = part.get("color")
            if not isinstance(color, list) or len(color) != 3 or tau < 0:
                raise ValueError("media needs nonnegative tau and a linear RGB color")
            color = [finite(c, "color") for c in color]
            if min(color) < 0:
                raise ValueError("negative color")
            media.append(dict(id=source_id(part.get("id")), tau=tau, color=color))
    else:
        r, g, b, a = rgba_value(raw.get("rgba"))
        if a == 1:
            raise ValueError("finite volume requires alpha < 1; use a surface for opacity")
        color = [v / a if a else 0.0 for v in (r, g, b)]
        if not all(math.isfinite(c) for c in color):
            raise ValueError("volume straight color exceeds float64 range")
        media = [dict(id=source_id(raw.get("id")), tau=-math.log1p(-a), color=color)]
    return dict(kind=kind, z=z, back=back, media=media)


def open_text(path, mode):
    return (gzip.open if str(path).endswith(".gz") else open)(path, mode + "t", encoding="utf8")


def read(path, *, for_composition=False, metadata=None):
    """Expand scanline runs as references; validate at the first affected pixel."""
    with open_text(path, "r") as f:
        data = json.load(f)
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError(f"{path}: expected format {FORMAT}")
    product = data.get("product")
    if product is not None:
        if not isinstance(product, dict) or type(product.get("holdout_applied")) != bool:
            raise ValueError(f"{path}: invalid deep product metadata")
        if metadata is not None:
            metadata.update(product)
        if for_composition and product["holdout_applied"]:
            raise ValueError("input is a deep product with baked holdouts; reopen its exported "
                             "bundle with 'edit SESSION --move ID DZ', or compose the original layers")
    w, h = data.get("width"), data.get("height")
    rows = data.get("rows")
    if any(type(n) != int or n < 1 for n in (w, h)) or not isinstance(rows, list) or len(rows) != h:
        raise ValueError(f"{path}: invalid dimensions or scanline count")
    pixels = []
    for y, row in enumerate(rows):
        x = 0
        if not isinstance(row, list):
            raise ValueError(f"{path}: invalid scanline {y}")
        for run in row:
            try:
                if not isinstance(run, list) or len(run) != 2:
                    raise ValueError("expected [count,samples]")
                count, samples = run
                if type(count) != int or count < 1 or count > w-x or not isinstance(samples, list):
                    raise ValueError("invalid count or sample array")
                samples = [normalize(s) for s in samples]
            except ValueError as e:
                raise ValueError(f"{path}: pixel ({x},{y}): {e}") from e
            pixels.extend([samples] * count)
            x += count
        if x != w:
            raise ValueError(f"{path}: scanline {y} contains {x}/{w} pixels")
    return w, h, pixels


def write(path, w, h, pixels, *, product=None):
    rows = []
    for y in range(h):
        runs = []
        for pixel in pixels[y*w:(y+1)*w]:
            if runs and pixel == runs[-1][1]:
                runs[-1][0] += 1
            else:
                runs.append([1, pixel])
        rows.append(runs)
    with open_text(path, "w") as f:
        image = dict(format=FORMAT, width=w, height=h, rows=rows)
        if product is not None:
            image["product"] = product
        json.dump(image, f, allow_nan=False, separators=(",", ":"))


def split(samples, cutoff=None):
    """Canonical order: arriving slab, ordered surfaces, outgoing slab."""
    surfaces = defaultdict(list)
    volumes = []
    edges = set()
    identities = set()
    for s in samples:
        z = s["z"]
        if cutoff is not None and z >= cutoff:
            continue
        if s["kind"] == "surface":
            key = (z, s["order"], s["id"])
            if key in identities:
                raise ValueError(f"ambiguous coincident surface {key}; assign separate order or id")
            identities.add(key)
            edges.add(z)
            surfaces[z].append(s)
        else:
            end = min(s["back"], cutoff) if cutoff is not None else s["back"]
            edges.update([z, end])
            volumes.append(s)
    depths = sorted(edges)
    result = []
    for i, z in enumerate(depths):
        result.extend(sorted(surfaces[z], key=lambda s: (s["order"], s["id"])))
        if i + 1 == len(depths):
            continue
        back = depths[i+1]
        media = []
        for s in volumes:
            if s["z"] <= z and s["back"] >= back:
                fraction = (back-z) / (s["back"]-s["z"])
                for m in s["media"]:
                    if m["tau"]:
                        media.append(dict(id=m["id"], tau=m["tau"] * fraction, color=m["color"]))
        if media:
            media.sort(key=lambda m: (m["id"], m["color"], m["tau"]))
            result.append(dict(kind="volume", z=z, back=back, media=media))
    return result


def evaluate(samples, trace=False):
    """Keep transmission separately so small alphas survive and dense media attenuate."""
    transmission = 1.0
    total = [0.0] * 4
    steps = []
    for s in samples:
        if s["kind"] == "volume":
            tau = math.fsum(m["tau"] for m in s["media"])
            a = -math.expm1(-tau)
            after = math.exp(-tau)
            share = [m["tau"]/tau if tau else 0.0 for m in s["media"]]
            rgb = [a * math.fsum(m["color"][i]*v for m, v in zip(s["media"], share))
                   for i in range(3)]
            ids = [m["id"] for m in s["media"]]
        else:
            *rgb, a = s["rgba"]
            after = 1-a
            ids, share = [s["id"]], [1.0]
        addition = [transmission * v for v in (*rgb, a)]
        for i in range(4):
            total[i] += addition[i]
        if trace:
            steps.append(dict(kind=s["kind"], z=s["z"], back=s.get("back", s["z"]),
                              ids=ids, extinction_shares=share, transmission_in=transmission,
                              local_rgba=[*rgb, a], add_rgba=addition,
                              transmission_out=transmission*after, cumulative_rgba=total.copy()))
        transmission *= after
    total[3] = min(1.0, total[3])
    return total, steps
