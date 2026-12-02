"""Measure observed stellar aperture flux on a local, calibrated 2-D FITS plane."""
import argparse
import csv
import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.stats import mad_std
from photutils.geometry import circular_overlap_grid


def read_plane(hdus, index):
    if index < 0 or index >= len(hdus):
        raise ValueError(f"HDU {index} does not exist (file has {len(hdus)} HDUs)")
    hdu = hdus[index]
    if not isinstance(hdu, (fits.PrimaryHDU, fits.ImageHDU, fits.CompImageHDU)) or hdu.data is None or hdu.data.ndim != 2:
        raise ValueError(f"HDU {index} must contain a 2-D image; select it with --hdu or --mask-hdu")
    return hdu


def read_targets(path, defaults, origin):
    targets = []
    names = set()
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream, strict=True)
        try:
            if not reader.fieldnames or not {"id", "x", "y"} <= set(reader.fieldnames):
                raise ValueError("source CSV requires the header id,x,y")
            allowed = {"id", "x", "y", "radius", "sky_inner", "sky_outer"}
            if len(set(reader.fieldnames)) != len(reader.fieldnames) or set(reader.fieldnames) - allowed:
                raise ValueError("source CSV has an unknown or duplicate column")
            for row in reader:
                try:
                    if None in row:
                        raise ValueError("extra CSV values")
                    name = (row["id"] or "").strip()
                    if not name or name in names:
                        raise ValueError("source id must be nonempty and unique")
                    x, y = float(row["x"]), float(row["y"])
                    radii = [float(row.get(key) or default) for key, default in zip(
                        ("radius", "sky_inner", "sky_outer"), defaults)]
                    if not all(map(math.isfinite, [x, y, *radii])):
                        raise ValueError("coordinates and radii must be finite")
                    if not 0 < radii[0] <= radii[1] < radii[2] or radii[2] > 1e8:
                        raise ValueError("require 0 < radius <= sky_inner < sky_outer <= 1e8 pixels")
                    targets.append((name, x-origin, y-origin, *radii))
                    names.add(name)
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc
        except csv.Error as exc:
            raise ValueError(f"{path}:{reader.reader.line_num}: {exc}") from exc
    if not targets:
        raise ValueError("source CSV contains no rows")
    return targets


def overlap(x, y, radius, box):
    left, right, bottom, top = box
    if left == right or bottom == top:
        return np.zeros((top-bottom, right-left))
    return circular_overlap_grid(
        left-.5-x, right-.5-x, bottom-.5-y, top-.5-y,
        right-left, top-bottom, radius, 1, 1)


def area_summary(weights, usable, nominal):
    on_chip = float(weights.sum())
    live = float(weights[usable].sum())
    missing = max(0., on_chip-live)
    edge = max(0., nominal-on_chip)
    return dict(nominal=nominal, on_image=on_chip, usable=live,
                masked=missing, off_image=edge)


def clipped_median(values, sigma, iterations):
    """Clip once per iteration against a median and a Gaussian-consistent MAD."""
    keep = np.ones(len(values), dtype=bool)
    for _ in range(iterations):
        if not keep.any():
            break
        core = values[keep]
        center = np.median(core)
        scale = float(mad_std(core))
        # Quantized constant skies may have a zero MAD. Strict equality
        # preserves the sky plateau and rejects isolated excursions.
        updated = keep & (np.abs(values-center) <= sigma*scale)
        if np.array_equal(updated, keep):
            break
        keep = updated
    return keep


def sky_direction(dx, dy, values, outer, source_weights, source_dx, source_dy, sky):
    """Fit a local sky plane only when the retained annulus surrounds the target."""
    angle = np.mod(np.arctan2(dy, dx), 2*np.pi)
    sectors = np.minimum((angle * (4/np.pi)).astype(int), 7)
    counts = np.bincount(sectors, minlength=8)
    supported = counts >= 3
    medians = [float(np.median(values[sectors == i])) if count else None
               for i, count in enumerate(counts)]
    diagnostic = dict(sector_counts=counts.tolist(), sector_medians=medians, status="insufficient_coverage")
    if sky is None or supported.sum() < 6 or np.any(~supported & ~np.roll(supported, 1)):
        return diagnostic

    # Scale position to the ring radius and center intensity to avoid a large
    # pedestal dominating the slope calculations. Huber weights downweight
    # neighbors that survive the initial annular sky clip.
    design = np.column_stack([np.ones(len(values)), dx/outer, dy/outer])
    centered = values-sky
    weights = np.ones(len(values))
    floor = 64*np.finfo(float).eps*max(1., float(np.max(np.abs(values))))
    for _ in range(8):
        root_weight = np.sqrt(weights)
        coeff, _, rank, _ = np.linalg.lstsq(design*root_weight[:, None], centered*root_weight, rcond=None)
        if rank < 3:
            return diagnostic
        residual = centered-design@coeff
        scatter = float(mad_std(residual))
        scale = max(floor, scatter)
        new_weights = np.minimum(1., 1.345*scale/np.maximum(np.abs(residual), floor))
        if np.max(np.abs(weights-new_weights)) < 1e-5:
            break
        weights = new_weights

    gx, gy = float(coeff[1]/outer), float(coeff[2]/outer)
    rise = 2*outer*math.hypot(gx, gy)
    # Sum the difference from the median sky directly: the source footprint
    # may be off-center because an edge or bad pixel removed part of it.
    shift = float(source_weights@(coeff[0]+gx*source_dx+gy*source_dy)) if len(source_weights) else None
    diagnostic.update(status="gradient" if rise > 3*max(scatter, floor) else "measured",
                      dx=gx, dy=gy, center_sky=float(sky+coeff[0]), ring_diameter_rise=rise,
                      direction_degrees=math.degrees(math.atan2(gy, gx)) % 360 if rise > floor else None,
                      residual_mad_sigma=scatter, plane_minus_median_background=shift)
    return diagnostic


def measure(data, mask, target, opts):
    name, x, y, radius, inner, outer = target
    ny, nx = data.shape
    def bounds(c, n):
        lo = max(0, min(n, math.floor(c-outer+.5)))
        hi = max(0, min(n, math.ceil(c+outer+.5)))
        return lo, hi
    x0, x1 = bounds(x, nx)
    y0, y1 = bounds(y, ny)
    box = x0, x1, y0, y1
    plane = data[y0:y1, x0:x1]
    good = np.isfinite(plane)
    if mask is not None:
        good &= mask[y0:y1, x0:x1] == 0
    source = overlap(x, y, radius, box)
    annulus = np.clip(overlap(x, y, outer, box)-overlap(x, y, inner, box), 0., 1.)
    aperture = area_summary(source, good, math.pi*radius**2)
    ring = area_summary(annulus, good, math.pi*(outer-inner)*(outer+inner))
    yy, xx = np.ogrid[y0:y1, x0:x1]
    dist = np.hypot(xx-x, yy-y)
    sampled = (dist >= inner) & (dist < outer)
    selected = sampled & good
    values = plane[selected]
    keep = clipped_median(values, opts.sigma, opts.iterations)
    retained = values[keep]
    sky = float(np.median(retained)) if len(retained) >= opts.min_sky else None
    source_good = (source > 0) & good
    raw = float(np.dot(plane[source_good], source[source_good])) if source_good.any() else None
    background = sky*aperture["usable"] if raw is not None and sky is not None else None
    net = raw-background if background is not None else None
    if any(v is not None and not math.isfinite(v) for v in (raw, background, net, sky)):
        raise ValueError(f"{name}: numerical overflow during photometry")
    flags = []
    for label, region in (("APERTURE", aperture), ("SKY", ring)):
        threshold = max(1e-12, 1e-10*region["nominal"])
        if region["off_image"] > threshold:
            flags.append(label+"_EDGE")
        if region["masked"] > threshold:
            flags.append(label+"_MASKED")
    if raw is None:
        flags.append("NO_APERTURE_DATA")
    if sky is None:
        flags.append("INSUFFICIENT_SKY")
    if len(values) > len(retained):
        flags.append("SKY_CLIPPED")
    if len(values) and len(retained) < .75*len(values):
        flags.append("HIGH_SKY_REJECTION")
    sky_y, sky_x = np.nonzero(selected)
    src_y, src_x = np.nonzero(source_good)
    direction = sky_direction(sky_x[keep]+x0-x, sky_y[keep]+y0-y, retained, outer,
                              source[source_good], src_x+x0-x, src_y+y0-y, sky)
    if direction["status"] == "insufficient_coverage":
        flags.append("SKY_DIRECTION_UNCONSTRAINED")
    elif direction["status"] == "gradient":
        flags.append("SKY_GRADIENT")
    result = dict(id=name, x=x, y=y, radius=radius, sky_inner=inner, sky_outer=outer,
                  aperture_area=aperture, sky_area=ring,
                  sky_centers=int(sampled.sum()), sky_invalid=int((sampled & ~good).sum()),
                  sky_used=len(retained), sky_rejected=len(values)-len(retained),
                  sky_median=sky, sky_mad_sigma=float(mad_std(retained)) if len(retained) else None,
                  sky_direction=direction, raw_sum=raw, background_sum=background, net_flux=net, flags=flags)
    if opts.pixels:
        rows = []
        accepted = np.zeros_like(good)
        accepted[selected] = keep
        for j, i in zip(*np.nonzero((source > 0) | sampled)):
            w = float(source[j,i])
            v = float(plane[j,i]) if np.isfinite(plane[j,i]) else None
            role = "aperture" if w else "sky"
            disposition = "used" if good[j,i] else "invalid"
            if role == "sky" and good[j,i] and not accepted[j,i]:
                disposition = "clipped"
            rows.append(dict(x=x0+int(i), y=y0+int(j), role=role, value=v,
                             aperture_weight=w, disposition=disposition,
                             raw_contribution=w*v if w and good[j,i] else None,
                             sky_sample=bool(sampled[j,i]),
                             sky_disposition=("used" if accepted[j,i] else
                                "clipped" if good[j,i] else "invalid") if sampled[j,i] else None))
        result["pixels"] = rows
    return result


def make_report(args):
    targets = read_targets(args.sources, (args.radius, args.sky_inner, args.sky_outer), args.origin)
    with fits.open(args.image, mode="readonly", memmap=False) as hdus:
        science = read_plane(hdus, args.hdu)
        data = np.asarray(science.data, dtype=np.float64)
        mask = read_plane(hdus, args.mask_hdu).data if args.mask_hdu is not None else None
        if mask is not None and data.shape != mask.shape:
            raise ValueError("mask and science image shapes differ")
        measurements = [measure(data, mask, target, args) for target in targets]
        return dict(schema_version=1, image=str(args.image), hdu=args.hdu,
                    extension=science.name, shape_yx=list(data.shape),
                    bunit=science.header.get("BUNIT"), mask_hdu=args.mask_hdu,
                    input_origin=args.origin, reported_origin=0, sigma=args.sigma,
                    iterations=args.iterations, min_sky=args.min_sky, sources=measurements)


def render(report, mode):
    if mode == "json":
        print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
        return
    if mode == "csv":
        fields = ["id","x","y","radius","sky_inner","sky_outer","raw_sum","sky_median","background_sum","net_flux",
                  "area_usable","area_masked","area_off_image","sky_used","sky_rejected","sky_dx","sky_dy",
                  "plane_minus_median_background","flags"]
        writer = csv.DictWriter(sys.stdout, fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for src in report["sources"]:
            area = src["aperture_area"]
            direction = src["sky_direction"]
            writer.writerow(dict(src, area_usable=area["usable"], area_masked=area["masked"],
                                 area_off_image=area["off_image"], sky_dx=direction.get("dx"),
                                 sky_dy=direction.get("dy"),
                                 plane_minus_median_background=direction.get("plane_minus_median_background"),
                                 flags="|".join(src["flags"])))
        return
    def number(value):
        return "—" if value is None else f"{value:.7g}"
    print(f'{report["image"]} [{report["hdu"]}:{report["extension"]}]  units {report["bunit"] or "unspecified"}')
    print("Source\tRaw sum\tUsable area\tSky/pix\tSky sum\tNet flux\tUsed sky\tFlags")
    for src in report["sources"]:
        print("\t".join([src["id"], number(src["raw_sum"]), number(src["aperture_area"]["usable"]),
            number(src["sky_median"]), number(src["background_sum"]), number(src["net_flux"]),
            str(src["sky_used"]), ",".join(src["flags"]) or "OK"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="local FITS file")
    parser.add_argument("sources", type=Path, help="CSV with id,x,y and optional per-source radii")
    parser.add_argument("--hdu", type=int, default=0, help="zero-based science HDU index (default 0)")
    parser.add_argument("--mask-hdu", type=int, help="same-file HDU with nonzero or nonfinite values marking unusable pixels")
    parser.add_argument("--origin", type=int, choices=(0,1), default=0, help="input pixel origin (1 for FITS/DS9 image coordinates)")
    parser.add_argument("--radius", type=float, default=3, help="source radius in pixels (default 3)")
    parser.add_argument("--sky-inner", type=float, default=5, help="inner sky radius (default 5)")
    parser.add_argument("--sky-outer", type=float, default=8, help="outer sky radius (default 8)")
    parser.add_argument("--sigma", type=float, default=3, help="median/MAD clip threshold (default 3)")
    parser.add_argument("--iterations", type=int, default=5, help="maximum sky clipping passes; 0 disables")
    parser.add_argument("--min-sky", type=int, default=8, help="minimum retained center samples for a flux (default 8)")
    parser.add_argument("--format", choices=("text","csv","json"), default="text")
    parser.add_argument("--pixels", action="store_true", help="include per-source pixel contributions in JSON")
    args = parser.parse_args(argv)
    if args.pixels and args.format != "json":
        parser.error("--pixels requires --format json")
    if not math.isfinite(args.sigma) or args.sigma <= 0 or args.iterations < 0 or args.min_sky < 1:
        parser.error("require positive finite sigma, nonnegative iterations, and min-sky >= 1")
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message="File may have been truncated.*")
            report = make_report(args)
        render(report, args.format)
    except (OSError, ValueError, Warning, OverflowError, EOFError) as exc:
        parser.exit(2, f"aperture-card: {exc}\n")
    return 1 if any(s["net_flux"] is None for s in report["sources"]) else 0


if __name__ == "__main__":
    sys.exit(main())
