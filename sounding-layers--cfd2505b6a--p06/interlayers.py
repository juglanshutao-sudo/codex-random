"""Compare consecutive strict warming runs using observed intervening levels."""


def merge_runs(runs, points, gaps, max_depth, max_drop):
    """Return unfiltered groups plus decisions about every intervening interval."""
    if not runs:
        return [], []
    by_line = {p["line"]: p for p in points}
    breaks = {g["line"]: g["reasons"] for g in gaps}
    groups, decisions = [], []

    def group(run):
        return dict(run, components=[[run["first_line"], run["last_line"]]], interlayers=[])

    active = group(runs[0])
    for left, right in zip(runs, runs[1:]):
        first, last = left["last_line"], right["first_line"]
        decision = dict(first_line=first, last_line=last,
                        left_run=[left["first_line"], first], right_run=[last, right["last_line"]])
        reasons = []
        barrier = [{"line": n, "reasons": breaks[n]} for n in range(first+1, last+1) if n in breaks]
        if barrier:
            reasons.append("observation_break")
            decision["blocked_at"] = barrier
        else:
            # Every intervening edge is flat or cooling: the endpoints give the
            # full loss. The input order is never sorted by height or temperature.
            depth = by_line[last]["z_m"] - by_line[first]["z_m"]
            drop = (by_line[first]["t10"] - by_line[last]["t10"]) / 10
            decision.update(depth_m=depth, drop_c=drop)
            if depth >= max_depth:
                reasons.append("depth_limit")
            if drop > max_drop:
                reasons.append("drop_limit")
            if by_line[right["last_line"]]["t10"] < by_line[first]["t10"]:
                reasons.append("peak_not_recovered")
        decision.update(merged=not reasons, reasons=reasons)
        decisions.append(decision)
        if reasons:
            groups.append(active)
            active = group(right)
        else:
            interval = dict(first_line=first, last_line=last, depth_m=depth, drop_c=drop)
            active["components"].append([right["first_line"], right["last_line"]])
            active["interlayers"].append(interval)
            bridge_step = max(by_line[n]["z_m"] - by_line[n-1]["z_m"] for n in range(first+1, last+1))
            active.update(last_line=right["last_line"], top_m=right["top_m"], top_c=right["top_c"],
                          depth_m=right["top_m"] - active["base_m"],
                          rise_c=(by_line[right["last_line"]]["t10"] - by_line[active["first_line"]]["t10"]) / 10,
                          end_reason=right["end_reason"], end_line=right["end_line"],
                          max_step_m=max(active["max_step_m"], right["max_step_m"], bridge_step))
    groups.append(active)
    return groups, decisions
