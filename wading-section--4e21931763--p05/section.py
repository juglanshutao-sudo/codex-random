"""Midsection discharge reduction for an explicitly bounded open-water traverse."""
import argparse
import csv
import hashlib
import io
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from plot_section import draw

FIELDS = ("station", "position", "depth", "method", "v02", "v06", "v08", "vmean", "note")
METHODS = {"dry": (), "wall": ("vmean",), "0.6": ("v06",), "0.2/0.8": ("v02", "v08")}
LENGTH = {"us": "ft", "si": "m"}


def number(value, field, where):
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"{where}: {field} requires a number, got {value!r}") from None
    if not math.isfinite(result):
        raise ValueError(f"{where}: {field} must be finite")
    return result


@dataclass
class Station:
    tag: str
    line: int
    x: float
    depth: float
    method: str
    mean: float
    note: str
    readings: dict


def read_stations(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    if len(reader.fieldnames or []) != len(FIELDS) or set(reader.fieldnames or []) != set(FIELDS):
        raise ValueError("CSV headers must contain exactly " + ",".join(FIELDS))
    rows, tags = [], set()
    for record in reader:
        line = reader.line_num
        if None in record or None in record.values():
            raise ValueError(f"line {line}: wrong column count")
        r = {key: value.strip() for key, value in record.items()}
        tag, method = r["station"], r["method"]
        where = f"line {line} station {tag!r}"
        if not tag or tag in tags:
            raise ValueError(f"{where}: missing or duplicate station ID")
        tags.add(tag)
        if method not in METHODS:
            raise ValueError(f"{where}: unknown method {method!r}")
        required = METHODS[method]
        readings = {k: number(r[k], k, where) for k in required}
        if any(r[k] for k in ("v02", "v06", "v08", "vmean") if k not in required):
            raise ValueError(f"{where}: extra velocity for method {method}")
        depth = number(r["depth"], "depth", where)
        if (method == "dry" and depth != 0) or (method != "dry" and depth <= 0):
            raise ValueError(f"{where}: dry requires depth 0, other methods require positive depth")
        if method == "wall" and not r["note"]:
            raise ValueError(f"{where}: record how the wall velocity was obtained in note")
        x = number(r["position"], "position", where)
        mean = math.fsum(v / len(readings) for v in readings.values())
        rows.append(Station(tag, line, x, depth, method, mean, r["note"], readings))
    if len(rows) < 3:
        raise ValueError("need both banks and at least one interior station")
    sign = 1 if rows[1].x > rows[0].x else -1
    for i, s in enumerate(rows):
        endpoint = i in (0, len(rows) - 1)
        if endpoint != (s.method in ("dry", "wall")):
            raise ValueError(f"line {s.line} station {s.tag!r}: banks require dry/wall, interiors require a point method")
        if i and (s.x - rows[i-1].x) * sign <= 0:
            raise ValueError(f"line {s.line} station {s.tag!r}: positions must be strictly monotonic")
    return rows


def read_metadata(raw):
    m = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(m, dict):
        raise ValueError("section JSON must be an object")
    for key in ("site", "measurement", "date"):
        if not isinstance(m.get(key), str) or not m[key].strip():
            raise ValueError(f"section JSON requires text field {key}")
    for key, allowed in (("units", LENGTH), ("start_bank", ("left", "right")),
                         ("velocity_positive", ("downstream",))):
        if m.get(key) not in tuple(allowed):
            raise ValueError(f"section JSON field {key} must be one of {', '.join(allowed)}")
    return m


def reduce_section(rows, meta, units):
    factor = {"si": 1, "us": .3048}[meta["units"]] / {"si": 1, "us": .3048}[units]
    opposite = "right" if meta["start_bank"] == "left" else "left"
    sections = []
    for i, s in enumerate(rows):
        previous, following = rows[max(i-1, 0)], rows[min(i+1, len(rows)-1)]
        bound1, bound2 = sorted(((previous.x / 2 + s.x / 2) * factor,
                                 (s.x / 2 + following.x / 2) * factor))
        width = abs((following.x - previous.x) / 2) * factor
        depth, velocity = s.depth * factor, s.mean * factor
        area = width * depth
        sections.append(dict(station=s.tag, source_line=s.line, bank=meta["start_bank"] if i == 0 else
                             opposite if i == len(rows)-1 else "", position=s.x*factor,
                             lower=bound1, upper=bound2, width=width, depth=depth,
                             method=s.method, **{k:s.readings[k]*factor if k in s.readings else ""
                                                 for k in ("v02","v06","v08","vmean")},
                             velocity=velocity, area=area, flow=area*velocity, note=s.note))
    net = math.fsum(s["flow"] for s in sections)
    gross = math.fsum(abs(s["flow"]) for s in sections)
    area = math.fsum(s["area"] for s in sections)
    width = math.fsum(s["width"] for s in sections)
    if not all(math.isfinite(n) for n in (net,gross,area,width)) or area <= 0 or width <= 0:
        raise ValueError("derived result outside representable range")
    messages = []
    if gross == 0:
        messages.append("STILL: all measured vertical mean velocities are zero.")
    if gross and abs(net) / gross < .05:
        messages.append("CANCELLATION: net magnitude is below 5% of gross throughput.")
    for s in sections:
        share = abs(s["flow"]) / gross * 100 if gross else None
        s["gross_pct"] = share
        flags = []
        if s["flow"] < 0:
            flags.append("REVERSE")
        if s["method"] == "wall":
            flags.append("WALL_BASIS")
        if share is not None and share > 10:
            flags.append("OVER_10")
        elif share is not None and share > 5:
            flags.append("OVER_5")
        s["flags"] = "|".join(flags)
    summary = dict(net_flow=net, gross_flow=gross, area=area, width=width,
                   mean_velocity=net/area, mean_depth=area/width, stations=len(rows),
                   flagged_stations=sum(bool(s["flags"]) for s in sections), notices=messages)
    return sections, summary


def run(meta_path, data_path, out, wanted):
    meta_raw, obs_raw = meta_path.read_bytes(), data_path.read_bytes()
    meta = read_metadata(meta_raw)
    rows = read_stations(obs_raw)
    units = wanted or meta["units"]
    sections, summary = reduce_section(rows, meta, units)
    label = LENGTH[units]
    units_map = dict(length=label, area=label+"²", velocity=label+"/s", flow=label+"³/s")
    sources = {"section_sha256": hashlib.sha256(meta_raw).hexdigest(),
               "observations_sha256": hashlib.sha256(obs_raw).hexdigest()}
    audit = dict(schema=1, measurement=meta, units=units_map, inputs=sources, summary=summary,
                 share_basis="100 * abs(station flow) / sum(abs(station flow)); undefined for still water")
    if out.exists():
        raise ValueError(f"output path already exists: {out}. Choose a new directory for this revision")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        bundle = Path(temp) / "bundle"
        bundle.mkdir()
        (bundle / "summary.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False, allow_nan=False)+"\n")
        with (bundle / "stations.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=sections[0], lineterminator="\n")
            writer.writeheader()
            for row in sections:
                writer.writerow({k: format(v, ".12g") if isinstance(v, float) else v for k,v in row.items()})
        (bundle / "section.svg").write_text(draw(meta, sections, summary, units_map), encoding="utf-8")
        bundle.rename(out)
    print(f"{meta['site']} | {summary['stations']} stations | {summary['width']:.6g} {label} wide")
    print(f"Net {summary['net_flow']:.9g} {label}³/s | area {summary['area']:.9g} {label}² | "
          f"{summary['flagged_stations']} stations flagged")
    for msg in summary["notices"]:
        print(msg)
    print(out)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("metadata", type=Path)
    cli.add_argument("observations", type=Path)
    cli.add_argument("--out", required=True, type=Path, help="new output directory")
    cli.add_argument("--units", choices=list(LENGTH), help="output system (defaults to input)")
    args = cli.parse_args()
    try:
        run(args.metadata, args.observations, args.out, args.units)
    except (OSError, ValueError, OverflowError, csv.Error) as err:
        cli.exit(2, f"section: {err}\n")


if __name__ == "__main__":
    main()
