"""Paired timeline of the same virtual traffic with two different tail lengths."""
from itertools import zip_longest


def round_decisions(report):
    return [{k: r[k] for k in ("number", "start", "candidates", "outcome", "survivors", "losses")}
            for r in report["rounds"]]


def frame_times(report):
    times = {f["name"]: {"attempts": report["attempts"][f["name"]], "first_start": None,
                         "win_start": None, "wait_to_win_start": None}
             for f in report["frames"]}
    arrivals = {f["name"]: f["arrival"] for f in report["frames"]}
    for r in report["rounds"]:
        for name in r["candidates"]:
            if times[name]["first_start"] is None:
                times[name]["first_start"] = r["start"]
        if r["outcome"] == "winner":
            name = r["survivors"][0]
            times[name]["win_start"] = r["start"]
            times[name]["wait_to_win_start"] = r["start"] - arrivals[name]
    return times


def compare_reports(base, variant):
    rounds = [round_decisions(base), round_decisions(variant)]
    first = None
    for number, (left, right) in enumerate(zip_longest(*rounds), 1):
        if left is None or right is None or any(
            left[k] != right[k] for k in ("candidates", "outcome", "survivors")
        ):
            first = number
            break
    left_times, right_times = frame_times(base), frame_times(variant)
    frames = []
    for frame in base["frames"]:
        name = frame["name"]
        left, right = left_times[name], right_times[name]
        lw, rw = left["wait_to_win_start"], right["wait_to_win_start"]
        frames.append({"name": name, "arrival": frame["arrival"], "base": left, "variant": right,
                       "wait_delta": None if lw is None or rw is None else rw - lw})
    return {"comparison": "tail_ticks", "base_tail": base["tail_ticks"],
            "variant_tail": variant["tail_ticks"], "first_changed_decision": first,
            "base_status": base["status"], "variant_status": variant["status"],
            "base_rounds": rounds[0], "variant_rounds": rounds[1], "frames": frames}


def render_comparison(report):
    lines = [f"TAIL TIMING  ·  base={report['base_tail']}  variant={report['variant_tail']} ticks",
             "Same arrivals. Decisions change when candidates or arbitration survivors change.",
             f"First changed decision: {report['first_changed_decision'] or '(none)'}"]
    for side in ("base", "variant"):
        lines.append(f"\n{side.upper()}  ·  {report[side + '_status']}")
        for r in report[side + "_rounds"]:
            losses = ", ".join(f"{e['frame']}@{e['field']}/t{e['tick']}" for e in r["losses"])
            lines.append(f"  R{r['number']} t={r['start']}  [{', '.join(r['candidates'])}]"
                         f" -> {r['outcome']} {', '.join(r['survivors'])}"
                         + (f"  | withdrew {losses}" if losses else ""))
    lines.append("\nWait from arrival to the START of the winning round (ticks).")
    lines.append("Frame  arrival  base -> variant  delta  | attempts base -> variant")
    for row in report["frames"]:
        left, right = row["base"], row["variant"]
        values = [s["wait_to_win_start"] for s in (left, right)]
        a, b = ["pending" if v is None else str(v) for v in values]
        delta = row["wait_delta"]
        signed = "n/a" if delta is None else f"{delta:+d}"
        lines.append(f"{row['name']}  {row['arrival']}  {a} -> {b}  {signed}"
                     f"  | {left['attempts']} -> {right['attempts']}")
    return "\n".join(lines)
