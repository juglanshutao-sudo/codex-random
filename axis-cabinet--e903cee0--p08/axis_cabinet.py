#!/usr/bin/env python3
"""Inspect variable-font release metadata and trace a design-space location."""
import argparse
import json
from pathlib import Path
import sys

from releases import compare
from cabinet import FontError, display_name, inspect_font, map_location


def safe_label(value):
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in value)


def findings_text(findings):
    if not findings:
        return ["No findings in the supported checks."]
    return [f'{f["severity"].upper()}  {f["code"]}  {f["location"]}  {f["detail"]}'
            for f in findings]


def summary(report, lang):
    def name(ident):
        return safe_label(display_name(report, ident, lang))

    family = 16 if 16 in report["names"] else 1
    lines = [name(family), "", "Axis     Minimum    Default    Maximum    Name"]
    for a in report["axes"]:
        lines.append(f'{a["tag"]}  {a["minimum"]:9g}  {a["default"]:9g}  {a["maximum"]:9g}'
                     f'    {name(a["name_id"])}' + ("  (hidden)" if a["hidden"] else ""))
        if a["points"]:
            lines.append("      avar  " + "  ".join(f"{x:.6g}→{y:.6g}" for x,y in a["points"]))
    lines += ["", "Named instances"]
    for inst in report["instances"]:
        coords = "  ".join(f"{k}={v:g}" for k,v in inst["coordinates"].items())
        ps = "" if inst["ps_name_id"] is None else f'  PS {name(inst["ps_name_id"])}'
        default = "  (default)" if inst["index"] == report["default_instance_record"] else ""
        lines.append(f'{inst["index"]:3}  {name(inst["name_id"])}  {coords}{ps}{default}')
    if report["default_instance_record"] is None:
        lines.append("     Default instance (implicit; axis defaults)")
    return "\n".join(lines + [""] + findings_text(report["findings"]))


def comparison_text(result):
    lines = [f'Explicit named records: {result["before_records"]} → {result["after_records"]}']
    for key, label in (("removed_axes", "Removed axes"), ("added_axes", "Added axes")):
        if result[key]:
            lines.append(label + ": " + ", ".join(result[key]))
    for curve in result["curves"]:
        line = f'{curve["tag"]}  maximum mapped-coordinate drift {curve["max_abs_drift"]:.8g}'
        if curve["witness"]:
            w = curve["witness"]
            line += f' at design {w["design"]:g} ({w["before"]:.6g} → {w["after"]:.6g})'
        lines.append(line)
    if not result["named_locations_comparable"]:
        lines.append("Axis sets differ. Named locations require matching axis tags for comparison.")
        return "\n".join(lines)
    counts = result["location_counts"]
    lines += ["", "Named locations: " + ", ".join(f"{v} {k}" for k,v in counts.items())]
    for item in result["changed_locations"]:
        point = "  ".join(f"{k}={v:g}" for k,v in item["coordinates"].items())
        labels = " → ".join(", ".join(safe_label(s) for s in side) or "∅"
                            for side in (item["before"], item["after"]))
        lines.append(f'{item["state"]:9} {point}  {labels}')
    return "\n".join(lines)


def coordinates(args, report):
    base = {}
    if args.instance is not None:
        if not 0 <= args.instance < len(report["instances"]):
            raise FontError(f"instance index {args.instance} outside available records")
        base = report["instances"][args.instance]["coordinates"]
    overrides = {}
    for pair in args.coordinate:
        key, sep, text = pair.partition("=")
        if not sep or key in overrides:
            raise FontError(f"expected a unique TAG=VALUE, got {pair!r}")
        try:
            overrides[key] = float(text)
        except ValueError:
            raise FontError(f"invalid coordinate {pair!r}") from None
    return map_location(report, {**base, **overrides})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for action, description in [("inspect","list axes, breakpoints and named records"),
                                ("audit","run supported release checks"),
                                ("map","trace a named or custom location"),
                                ("compare","check named locations and coordinate drift across two releases")]:
        cmd = sub.add_parser(action, help=description, description=description)
        cmd.add_argument("font", type=Path, help="stand-alone .ttf or .otf")
        cmd.add_argument("--json", action="store_true", help="emit structured JSON to stdout")
        if action == "compare":
            cmd.add_argument("candidate", type=Path, help="second release font")
        if action in ("inspect", "compare"):
            cmd.add_argument("--lang", default="en", help="preferred display language, e.g. fr-CA")
        if action == "audit":
            cmd.add_argument("--strict", action="store_true", help="also fail on warnings")
        if action == "map":
            cmd.add_argument("coordinate", nargs="*", metavar="TAG=VALUE")
            cmd.add_argument("--instance", type=int, help="base location from a zero-based instance index")
    args = parser.parse_args(argv)
    try:
        report = inspect_font(args.font.read_bytes())
        if args.command == "map":
            result = coordinates(args, report)
            body = ["Axis   Requested     Design      Linear       Mapped"]
            for a in result:
                note = "  clamped" if a["clamped"] else "  default" if a["defaulted"] else ""
                body.append(f'{a["tag"]}  {a["requested"]:10g} {a["design"]:10g}'
                            f'  {a["normalized"]:10.6f}  {a["mapped"]:10.6f}{note}')
            human = "\n".join(body)
        elif args.command == "compare":
            result = compare(report, inspect_font(args.candidate.read_bytes()), args.lang)
            human = comparison_text(result)
        elif args.command == "audit":
            result = report["findings"]
            human = "\n".join(findings_text(result))
        else:
            result = report
            human = summary(report, args.lang)
        print(json.dumps(result, indent=2, allow_nan=False) if args.json else human)
        if args.command == "audit" and any(args.strict or f["severity"] == "error" for f in result):
            return 1
        return 0
    except (OSError, FontError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
        else:
            print(f"axis cabinet: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
