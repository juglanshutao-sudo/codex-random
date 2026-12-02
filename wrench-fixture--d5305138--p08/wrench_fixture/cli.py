"""Reproducible file workflows: create, validate, edit, analyze, compare and scan."""
import argparse
import csv
import json
from pathlib import Path
import platform
import sys
import matplotlib
import numpy
import scipy
from . import __version__
from .model import Design, DesignError, number, write_json
from .replay import CertificateError, load_certificate, verify_domain
from .solver import solve, ray_capacity, robust_box, force_closure, force_domain

SUMMARY_FIELDS = ["variant", "case", "status", "total_normal_n", "load_factor", "load_factor_status", "tolerance_scale",
                  "tolerance_status", "requested_box_status", "requested_box_feasible", "residual_fx_n", "residual_fy_n", "residual_tz_nm", "limitation"]


def write_csv(path, rows, fields):
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def summary_row(variant, case):
    nominal, capacity, tolerance = case["nominal"], case["load_factor"], case["tolerance"]
    residual = nominal.get("verification", {}).get("residual", [None] * 3)
    return {"variant": variant, "case": case["id"], "status": nominal["status"], "total_normal_n": nominal["total_normal_n"],
            "load_factor": capacity.get("factor"), "load_factor_status": capacity["status"],
            "tolerance_scale": tolerance.get("scale_margin"), "tolerance_status": tolerance["status"],
            "requested_box_status": tolerance["requested_box_status"], "requested_box_feasible": tolerance["requested_box_feasible"],
            "residual_fx_n": residual[0], "residual_fy_n": residual[1], "residual_tz_nm": residual[2], "limitation": nominal.get("limitation", "none")}


def analyze_design(design, display_case=None, samples=64, include_domain=True):
    chosen = design.case(display_case)
    cases = [{"id": case.id, "nominal": solve(design, case.wrench), "load_factor": ray_capacity(design, case.wrench),
              "tolerance": robust_box(design, case.wrench, case.tolerance)} for case in design.load_cases]
    report = {"report_version": 1, "software": {"name": "wrench-fixture", "version": __version__, "python": platform.python_version(),
              "numpy": numpy.__version__, "scipy": scipy.__version__, "matplotlib": matplotlib.__version__},
              "design_name": design.name, "design_sha256": design.digest, "display_case": chosen.id,
              "conventions": {"wrench_order": ["Fx [N]", "Fy [N]", "Tz [N*m]"], "positive_moment": "counter-clockwise",
                              "normal": "fixture into object", "reference_origin_m": list(design.reference_origin)},
              "force_closure": force_closure(design), "cases": cases,
              "model_limits": "fixed contacts; rigid planar body; static Coulomb friction; no hardware certification"}
    if include_domain:
        report["force_domain"] = force_domain(design, chosen.wrench[2], samples)
    return report


def export_analysis(design, report, out, render=True):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    design.save(out / "design.resolved.json")
    write_json(out / "report.json", report)
    rows = [summary_row(design.name, case) for case in report["cases"]]
    write_csv(out / "summary.csv", rows, SUMMARY_FIELDS)
    contact_rows = []
    for case in report["cases"]:
        for row in case["nominal"]["contacts"]:
            contact_rows.append({"case": case["id"], "contact": row["id"], "enabled": row["enabled"],
                                 "fx_n": row["force_n"][0], "fy_n": row["force_n"][1], "normal_n": row["normal_n"],
                                 "tangent_n": row["tangent_n"], "cap_n": row["normal_cap_n"], "cap_utilization": row["cap_utilization"]})
    write_csv(out / "contacts.csv", contact_rows, ["case", "contact", "enabled", "fx_n", "fy_n", "normal_n", "tangent_n", "cap_n", "cap_utilization"])
    if "force_domain" in report:
        points = [{"angle_rad": p["angle_rad"], "fx_n": p["force_n"][0], "fy_n": p["force_n"][1],
                   "support_n": p["support_n"], "verified": p["verified"]} for p in report["force_domain"]["support_samples"]]
        write_csv(out / "force-domain.csv", points, ["angle_rad", "fx_n", "fy_n", "support_n", "verified"])
    lines = [f"# {design.name} — analysis", "", f"Design SHA-256: `{design.digest}`.", "",
             "N and N*m, about the saved reference origin; positive moment counter-clockwise; normals into object.", "",
             "| Case | Nominal status | Normal sum N | Wrench alpha | Box rho | Requested box |",
             "|---|---|---:|---:|---:|---|"]
    fmt = lambda v: "—" if v is None else f"{v:.6g}"
    for row in rows:
        lines.append(f"| {row['case']} | {row['status']} | {fmt(row['total_normal_n'])} | {fmt(row['load_factor'])} | {fmt(row['tolerance_scale'])} | {row['requested_box_status']} |")
    lines += ["", "## Interpretation", "", "Feasible allocations pass independent Cartesian equilibrium, cone, cap, disabled-contact and edge checks. Certified infeasibility requires a separately recomputed positive support-separation gap. Inspect report.json for the complete witness and numerical tolerances.", "",
              "Unlimited-force closure is separate from finite capacity. Alpha scales the full wrench about zero; rho scales the uncertainty half-widths about the nominal load, allowing a different contact allocation per realization. Neither is hardware certification.", "",
              "The displayed force slice fixes external Tz and is a sampled feasible inner polygon. Dashed Fx/Fy radii omit torque variation; the complete box is separately checked. Unknown results remain unverified.", "",
              "Reopen with `python -m wrench_fixture analyze design.resolved.json --out reopened`.", ""]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    if render:
        from .render import render_workbench
        render_workbench(design, report, out)
    return rows


def _pairs(values, label):
    result = {}
    for item in values:
        if "=" not in item:
            raise DesignError(f"{label}: use CONTACT=VALUE")
        cid, raw = item.split("=", 1)
        try:
            value = float(raw)
        except ValueError as exc:
            raise DesignError(f"{label}: '{raw}' is not a number") from exc
        if cid in result:
            raise DesignError(f"{label}: duplicate contact '{cid}'")
        result[cid] = number(value, label)
    return result


def _vector_pairs(values, label):
    result = {}
    for item in values:
        if "=" not in item:
            raise DesignError(f"{label}: use CONTACT=X,Y")
        cid, raw = item.split("=", 1)
        if cid in result:
            raise DesignError(f"{label}: duplicate contact '{cid}'")
        try:
            pair = [number(float(v), label) for v in raw.split(",")]
        except ValueError as exc:
            raise DesignError(f"{label}: expected two finite numbers") from exc
        if len(pair) != 2:
            raise DesignError(f"{label}: expected X,Y")
        result[cid] = pair
    return result


def _edit_options(parser):
    for name in ["disable", "enable"]:
        parser.add_argument("--" + name, action="append", default=[], metavar="CONTACT")
    parser.add_argument("--mu", action="append", default=[], metavar="CONTACT=VALUE")
    parser.add_argument("--cap", action="append", default=[], metavar="CONTACT=NEWTONS")
    parser.add_argument("--position-m", action="append", default=[], metavar="CONTACT=X,Y", help="contact position in metres, independent of input units")
    parser.add_argument("--normal", action="append", default=[], metavar="CONTACT=NX,NY", help="nonzero inward direction, normalized on save")


def _edited(args):
    return Design.load(args.design).edited(disable=args.disable, enable=args.enable, mu=_pairs(args.mu, "--mu"), caps=_pairs(args.cap, "--cap"), name=getattr(args, "name", None),
        positions=_vector_pairs(args.position_m, "--position-m"), normals=_vector_pairs(args.normal, "--normal"))


def has_uncertainty(report):
    for case in report["cases"]:
        if case["nominal"]["status"] not in {"feasible", "infeasible_certified"}:
            return True
        if case["load_factor"]["status"] == "numerical_uncertainty" or case["tolerance"]["status"] == "numerical_uncertainty":
            return True
        if case["tolerance"]["requested_box_status"] == "unverified":
            return True
    return report.get("force_domain", {}).get("status") == "numerical_uncertainty"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wrench-fixture", description="Bounded planar fixture LPs with independent equilibrium and infeasibility evidence.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="create an opposed-jaw benchmark design")
    init.add_argument("output")
    val = sub.add_parser("validate", help="validate strict JSON and print SI summary")
    val.add_argument("design")
    edit = sub.add_parser("edit", help="modify and save an SI design; reopen and verify its digest")
    edit.add_argument("design")
    edit.add_argument("--out", required=True)
    edit.add_argument("--name")
    _edit_options(edit)
    ana = sub.add_parser("analyze", help="solve all cases and tolerances; export JSON/CSV/SVG/PNG")
    ana.add_argument("design")
    ana.add_argument("--out", required=True)
    ana.add_argument("--case", help="display case; all cases are still solved")
    ana.add_argument("--samples", type=int, default=64)
    ana.add_argument("--no-render", action="store_true")
    ana.add_argument("--require-feasible", action="store_true", help="exit 4 if any nominal case is not feasible")
    _edit_options(ana)
    comp = sub.add_parser("compare", help="compare designs under identical SI scenarios")
    comp.add_argument("designs", nargs="+")
    comp.add_argument("--out", required=True)
    comp.add_argument("--no-render", action="store_true")
    scan = sub.add_parser("scan", help="sweep complete load, one contact mu, or one normal cap")
    scan.add_argument("design")
    scan.add_argument("--case")
    scan.add_argument("--parameter", required=True, choices=["load", "mu", "cap"])
    scan.add_argument("--contact")
    scan.add_argument("--values", required=True, help="1–200 distinct nonnegative comma-separated values")
    scan.add_argument("--out", required=True)
    scan.add_argument("--no-render", action="store_true")
    refine = sub.add_parser("refine", help="adaptive rational inner/outer force slice with replayable error bound")
    refine.add_argument("design")
    refine.add_argument("--case")
    refine.add_argument("--out", required=True)
    refine.add_argument("--budget", type=int, default=48, help="maximum support LP calls, 1–128")
    refine.add_argument("--tolerance", type=float, default=.05, help="absolute force-space distance target in N")
    refine.add_argument("--no-render", action="store_true")
    _edit_options(refine)
    replay = sub.add_parser("replay", help="independently audit a saved force-slice certificate; no LP solves")
    replay.add_argument("design")
    replay.add_argument("certificate")
    replay.add_argument("--out", help="optional JSON audit output")
    args = parser.parse_args(argv)
    try:
        if args.command == "replay":
            design = Design.load(args.design)
            audit = verify_domain(design, load_certificate(args.certificate))
            if args.out:
                write_json(args.out, audit)
            print(json.dumps(audit, ensure_ascii=False, indent=2))
            return 0 if audit["passed"] else 4
        if args.command == "refine":
            from fractions import Fraction
            from .certified import adaptive_domain, seal
            design = _edited(args)
            case = design.case(args.case)
            report = adaptive_domain(design, case.wrench[2], tolerance=args.tolerance, budget=args.budget)
            report["display_case"] = case.id
            report["software"] = {"name": "wrench-fixture", "version": __version__, "python": platform.python_version(), "scipy": scipy.__version__}
            seal(report)
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            design.save(out / "design.resolved.json")
            write_json(out / "certificate.json", report)
            audit = verify_domain(Design.load(out / "design.resolved.json"), load_certificate(out / "certificate.json"))
            write_json(out / "replay.json", audit)
            if not audit["passed"]:
                raise DesignError("saved adaptive certificate failed independent replay: " + audit["error"])
            samples = [{"query": i, "ux": s["direction_n"][0], "uy": s["direction_n"][1],
                        "fx_n": s["point_n"][0], "fy_n": s["point_n"][1], "support_exact": s["support_exact"],
                        "multiplier_exact": s["multiplier_exact"], "lp_status": s["lp"]["status"],
                        "lp_moment_residual_exact": s["lp"].get("moment_residual_exact"),
                        "exact_candidates_checked": s["exact_candidates_checked"]} for i, s in enumerate(report["samples"], 1)]
            write_csv(out / "samples.csv", samples, ["query", "ux", "uy", "fx_n", "fy_n", "support_exact", "multiplier_exact", "lp_status", "lp_moment_residual_exact", "exact_candidates_checked"])
            write_csv(out / "bounds.csv", report["trace"], ["queries", "area_inner_exact", "area_outer_exact", "hausdorff_squared_upper_exact"])
            if not args.no_render:
                from .adaptive_render import render_adaptive
                render_adaptive(design, report, out)
            gap = report["hausdorff_upper_n"]
            print(f"{report['status']}: {report['query_count']}/{report['budget']} support LP calls; distance upper N={gap}; independent replay passed")
            print(f"Saved {out / 'certificate.json'} and design.resolved.json; exact bounds apply to the saved generator model.")
            return 0 if report["status"] in {"target_met", "empty"} else 3
        if args.command == "init":
            if Path(args.output).exists():
                raise DesignError(f"refusing to overwrite existing '{args.output}'")
            design = Design.from_dict({"schema_version": 1, "name": "Opposed-jaw benchmark", "units": {"position": "mm", "force": "N", "moment": "N*m"},
                "outline": [[-50, -25], [50, -25], [50, 25], [-50, 25]],
                "contacts": [{"id": "left", "position": [-50, 0], "normal": [1, 0], "mu": .5, "normal_cap": 40},
                             {"id": "right", "position": [50, 0], "normal": [-1, 0], "mu": .5, "normal_cap": 40}],
                "load_cases": [{"id": "lift", "wrench": [0, -20, 0], "tolerance": [0, 2, .1]},
                               {"id": "torque", "wrench": [0, 0, 1]}, {"id": "lever_overload", "wrench": [0, -30, .8]}]})
            design.save(args.output)
            print(f"Created {args.output}; normalized units m, N, N*m")
            return 0
        if args.command == "validate":
            design = Design.load(args.design)
            print(json.dumps({"valid": True, "name": design.name, "contacts": len(design.contacts), "available_contacts": sum(c.available for c in design.contacts),
                              "cases": len(design.load_cases), "sha256": design.digest, "internal_units": "m, N, N*m"}, indent=2))
            return 0
        if args.command == "edit":
            design = _edited(args)
            design.save(args.out)
            if Design.load(args.out).digest != design.digest:
                raise DesignError("saved design did not round-trip exactly")
            print(f"Saved and reopened {args.out}; SHA-256 {design.digest}")
            return 0
        if args.command == "analyze":
            design = _edited(args)
            report = analyze_design(design, args.case, args.samples)
            rows = export_analysis(design, report, args.out, not args.no_render)
            for row in rows:
                normal = "—" if row["total_normal_n"] is None else f"{row['total_normal_n']:.6g} N"
                factor = row["load_factor_status"] if row["load_factor"] is None else f"{row['load_factor']:.6g}"
                print(f"{row['case']:<22} {row['status']:<29} normal={normal:<13} alpha={factor} box={row['requested_box_status']}")
            print(f"Report: {Path(args.out) / 'report.json'}; effective design: design.resolved.json")
            if has_uncertainty(report):
                return 3
            return 4 if args.require_feasible and any(row["status"] != "feasible" for row in rows) else 0
        if args.command == "compare":
            if not 2 <= len(args.designs) <= 16:
                raise DesignError("compare requires 2–16 designs")
            designs = [Design.load(p) for p in args.designs]
            scenarios = {c.id: (c.wrench, c.tolerance) for c in designs[0].load_cases}
            if any({c.id: (c.wrench, c.tolerance) for c in d.load_cases} != scenarios for d in designs[1:]):
                raise DesignError("comparison requires identical case IDs, SI external wrenches and tolerance radii")
            if len({d.name for d in designs}) != len(designs):
                raise DesignError("comparison names must be unique; use edit --name")
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            reports = [analyze_design(d, include_domain=False) for d in designs]
            rows = [summary_row(d.name, case) for d, report in zip(designs, reports) for case in report["cases"]]
            write_json(out / "comparison.json", {"report_version": 1, "same_scenarios_verified": True, "reports": reports})
            write_csv(out / "comparison.csv", rows, SUMMARY_FIELDS)
            for i, d in enumerate(designs):
                d.save(out / f"design-{i + 1}.json")
            if not args.no_render:
                from .render import render_comparison
                render_comparison(rows, out)
            print(f"Compared {len(designs)} designs over {len(scenarios)} identical cases; {out / 'comparison.csv'}")
            return 3 if any(has_uncertainty(r) for r in reports) else 0
        if args.command == "scan":
            design = Design.load(args.design)
            case = design.case(args.case)
            if args.parameter != "load" and not args.contact:
                raise DesignError("--contact is required for mu/cap scans")
            if args.parameter == "load" and args.contact:
                raise DesignError("--contact does not apply to load scans")
            try:
                values = [number(float(v), "--values") for v in args.values.split(",")]
            except ValueError as exc:
                raise DesignError(f"--values: expected finite comma-separated numbers ({exc})") from exc
            if not 1 <= len(values) <= 200 or min(values) < 0 or len(set(values)) != len(values):
                raise DesignError("--values: provide 1–200 distinct nonnegative values")
            rows, details = [], []
            for value in values:
                variant, wrench = design, case.wrench
                if args.parameter == "load":
                    wrench = tuple(value * v for v in wrench)
                elif args.parameter == "mu":
                    variant = design.edited(mu={args.contact: value})
                else:
                    variant = design.edited(caps={args.contact: value})
                result, capacity = solve(variant, wrench), ray_capacity(variant, case.wrench)
                rows.append({"value": value, "parameter": args.parameter, "contact": args.contact or "all", "case": case.id,
                             "status": result["status"], "total_normal_n": result["total_normal_n"], "load_factor_of_original": capacity["factor"],
                             "capacity_status": capacity["status"], "limitation": result.get("limitation", "none")})
                details.append({"value": value, "result": result, "capacity_of_original_wrench": capacity})
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            design.save(out / "design.resolved.json")
            write_json(out / "scan.json", {"design_sha256": design.digest, "parameter": args.parameter, "contact": args.contact, "case": case.id, "points": details})
            write_csv(out / "scan.csv", rows, ["value", "parameter", "contact", "case", "status", "total_normal_n", "load_factor_of_original", "capacity_status", "limitation"])
            if not args.no_render:
                from .render import render_scan
                render_scan(rows, args.parameter + (f" at {args.contact}" if args.contact else " multiplier"), out)
            print(f"Solved {len(values)} scan points; {out / 'scan.csv'}")
            return 3 if any(r["status"] not in {"feasible", "infeasible_certified"} or r["capacity_status"] == "numerical_uncertainty" for r in rows) else 0
    except (DesignError, CertificateError, OSError, json.JSONDecodeError) as exc:
        print(f"wrench-fixture: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
