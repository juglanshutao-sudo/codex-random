"""Print a shop ticket or stream the complete decision as JSON."""
import argparse
from decimal import Decimal
import json
from fractions import Fraction as F
from pathlib import Path
import sys
from season import exact, solve


def human(q):
    """Keep finite values compact and distinguish approximations."""
    value = exact(F(q))
    if '/' in value or ('.' in value and len(value.split('.')[1]) > 8):
        decimal = Decimal(q.numerator) / Decimal(q.denominator)
        return f"≈{decimal:.5f}"
    return value


def ticket(r):
    hi = r["continuous"]
    grid = r["grid"]
    unit = r["unit"]
    def line(label, value):
        return f"{label:<19} {value}"
    mc, fit, tol, frame = (r[k] for k in ("moisture_pct", "fit", "tolerance", "frame"))
    def binding(bounds):
        return ", ".join(b["state"] + "/" + b["side"] for b in bounds)
    lines = [f"SLOT SEASON  /  {r['name']}", line("Decision", r["status"]),
             line("Fit required", "assembly at shop MC + dry/wet service"),
             line("Units", unit), line("Panel", f"{r['panel']['species']} · {r['panel']['grain']}"),
             line("DCC per 1% MC", human(r["coefficient"])), line("Model", r["basis"]),
             line("MC dry / shop / wet", " / ".join(human(mc[k]) for k in ("dry","shop","wet")) + " %"),
             line("Opening ± error", f"{human(frame['opening'])} ± {human(tol['opening'])}"),
             line("Grooves L / R", f"{human(frame['left'])} / {human(frame['right'])} ± {human(tol['groove'])} each"),
             line("Minimum per edge", f"hold {human(fit['engagement'])}, gap {human(fit['clearance'])}"),
             line("Cut tolerance", "±" + human(tol["cut"])),
             line("Center (+ right)", f"{human(r['centering']['offset'])} ± {human(r['centering']['error'])} {unit}"),
             line("Lower bound", human(hi["minimum"]) + "  (" + binding(hi["limiting_minimum"]) + ")"),
             line("Upper bound", human(hi["maximum"]) + "  (" + binding(hi["limiting_maximum"]) + ")"),
             line("Grid", f"{human(grid['increment'])} {unit} × integer; {grid['count']} permissible cuts")]
    if grid["count"]:
        lines.append(line("Allowed marks", exact(grid["first_at_or_above_min"]) + " to " + exact(grid["last_at_or_below_max"])))
    elif r["status"] == "infeasible_grid":
        lines.append(line("Adjacent misses", f"{human(r['witness']['below_lower'])} below; {human(r['witness']['above_upper'])} above"))
    else:
        lines.append(line("Bound conflict", human(r["witness"]["lower_exceeds_upper_by"]) + " " + unit))
    for key, title in (("recommendation", "NOMINAL CUT"), ("measured_trial", "MEASURED TRIAL")):
        if key not in r:
            continue
        row = r[key]
        lines.extend(["", f"{title}   {exact(row['cut'])} {unit}   {'PASS' if row['passes'] else 'FAIL'}"])
        if key == "measured_trial":
            lines.append("Measured width at shop MC; on cutting grid: " + str(row["on_grid"]))
        placement = row["placement"]
        nearest = placement["nearest_feasible_target"]
        if nearest is None:
            lines.append("  No installation target can fit this cut with the specified centering error.")
        else:
            lines.append(f"  Installation targets with ±{human(r['centering']['error'])} error: "
                         f"{exact(placement['target_min'])} to {exact(placement['target_max'])} {unit} (+ right)")
            lines.append(f"  Closest usable target: {exact(nearest)} {unit}")
        available = placement["max_error_at_target"]
        if available is not None:
            lines.append(f"  Maximum ± centering error at requested target: {exact(available)} {unit}")
        for state, v in row["states"].items():
            lines.append(f"  {state}  width {human(v['width_min'])} .. {human(v['width_max'])} {unit}")
            for side, e in v["edges"].items():
                lines.append(f"    {side:<5} min hold {human(e['engagement_min'])}, min gap {human(e['clearance_min'])} {unit}")
                lines.append(f"          surplus hold {human(e['engagement_margin'])}, gap {human(e['clearance_margin'])}")
    lines.extend(["", "Assume a fixed opening and a restraint maintaining the stated center range.", "USDA estimates describe species averages at 6–14% wood MC."])
    return "\n".join(lines)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", help="UTF-8 job JSON or - for standard input")
    parser.add_argument("--format", choices=("ticket", "json"), default="ticket")
    args = parser.parse_args()
    try:
        source = sys.stdin.read() if args.job == "-" else Path(args.job).read_text(encoding="utf-8")
        job = json.loads(source, parse_float=str, object_pairs_hook=unique)
        result = solve(job)
        print(json.dumps(result, default=exact, indent=2, ensure_ascii=False) if args.format == "json" else ticket(result))
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
