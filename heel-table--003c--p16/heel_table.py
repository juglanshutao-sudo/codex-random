"""Generate a repeatable 2-D heel table, waterlines and a section plate."""
import argparse
import csv
import filecmp
import json
from pathlib import Path
import sys
import tempfile

from equilibria import analyze
from hydrostatics import solve
from section_input import read_case


def write_outputs(directory, case):
    states = [solve(case.points, case.target, case.gravity, a) for a in case.angles]
    view = next((s for s in states if s.heel == case.focus), None)
    if view is None:
        view = solve(case.points, case.target, case.gravity, case.focus)
    with (directory / "curve.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["heel_deg", "water_z_m", "draft_m", "area_m2", "residual_m2",
                         "B_x_m", "B_z_m", "G_x_m", "G_z_m", "signed_GZ_m",
                         "waterline_width_m"])
        for s in states:
            draft = s.water_z - min(p[1] for p in s.hull)
            width = sum(r - l for l, r in s.spans)
            writer.writerow([s.heel, s.water_z, draft, s.area, s.area - case.target,
                             *s.b, *s.g, s.gz, width])
    with (directory / "waterlines.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["heel_deg", "segment", "left_x_m", "right_x_m", "water_z_m"])
        for s in states:
            for i, (left, right) in enumerate(s.spans, 1):
                writer.writerow([s.heel, i, left, right, s.water_z])
    scale = max(max(axis) - min(axis) for axis in zip(*case.points))
    equilibrium = analyze(states, lambda a: solve(case.points, case.target, case.gravity, a).gz,
                          scale)
    (directory / "equilibria.json").write_text(json.dumps(equilibrium, indent=2) + "\n",
                                                encoding="utf-8")
    effective_case = {"name": case.name, "section_m": case.points, "area_m2": case.target,
                      "gravity_m": case.gravity, "sweep_deg": case.sweep_spec,
                      "focus_deg": case.focus}
    (directory / "case.json").write_text(json.dumps(effective_case, ensure_ascii=False,
                                                    indent=2) + "\n", encoding="utf-8")
    section = {
        "name": case.name, "frame": "Earth: x right, z up, clockwise positive heel",
        "heel_deg": view.heel, "water_z_m": view.water_z, "target_area_m2": case.target,
        "area_m2": view.area, "signed_GZ_m": view.gz, "buoyancy_m": view.b,
        "gravity_m": view.g, "rotated_hull_m": view.hull, "wet_integration_path_m": view.wet,
        "waterline_intervals_x_m": view.spans,
    }
    (directory / "section.json").write_text(json.dumps(section, indent=2, ensure_ascii=False)
                                              + "\n", encoding="utf-8")
    from chart import render
    render(directory / "plate.png", case, states, view, equilibrium["events"])
    return len(states), max(abs(s.area - case.target) for s in states), view.gz, equilibrium["events"]


def run(case, destination):
    """Publish a whole new result directory; an identical repeated run is a no-op."""
    destination = Path(destination).absolute()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".heel-", dir=destination.parent) as tmp:
        ready = Path(tmp) / "result"
        ready.mkdir()
        summary = write_outputs(ready, case)
        try:
            ready.rename(destination)
        except OSError:
            if not destination.is_dir() or destination.is_symlink():
                raise ValueError(f"choose a new output directory: {destination}") from None
            files = {p.name for p in ready.iterdir()}
            if ({p.name for p in destination.iterdir()} != files
                or any(not (destination / f).is_file() or
                       not filecmp.cmp(ready / f, destination / f, shallow=False) for f in files)):
                raise ValueError(f"output already contains different files; choose a new directory: "
                                 f"{destination}") from None
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case", type=Path, help="JSON section and loading case")
    p.add_argument("--out", required=True, type=Path, help="result directory")
    p.add_argument("--area", type=float, help="override submerged area (m²)")
    p.add_argument("--gravity", type=float, nargs=2, metavar=("X", "Z"),
                   help="override body-frame centre of gravity (m)")
    p.add_argument("--sweep", type=float, nargs=3, metavar=("START", "STOP", "STEP"),
                   help="inclusive angle range (deg); positive step")
    p.add_argument("--focus", type=float, help="section illustration angle (deg)")
    args = p.parse_args()
    try:
        case = read_case(args.case, area=args.area, gravity=args.gravity,
                         sweep_deg=args.sweep, focus=args.focus)
        n, residual, gz, events = run(case, args.out)
    except (ValueError, OSError, ImportError, RecursionError) as err:
        p.exit(2, f"heel_table: {err}\n")
    for event in events:
        if event["kind"] == "crossing":
            print(f"{event['heel_deg']:+.7f}°  {event['classification']}")
        else:
            print(f"{event['sample_interval_deg']}°  {event['kind']} (unresolved)")
    print(f"{n} angles | peak area residual {residual:.4g} m² | "
          f"GZ({case.focus:+g}°) = {gz:+.6f} m\n{args.out}")


if __name__ == "__main__":
    sys.exit(main())
