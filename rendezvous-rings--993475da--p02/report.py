"""Render the deterministic, paired results from trial-level measurements."""
from fractions import Fraction
from statistics import mean, median


def span(values):
    return f"{median(values):.3f} [{min(values):.3f}, {max(values):.3f}]"


def report(config, rows):
    lines = ["# Placement experiment", "",
             "Peak is busiest node divided by mean. Brackets give the full seed range around the median. "
             "Movement columns are median fractions of all distinct keys or all request units. "
             "The two events start from the same base membership.", ""]
    for case in config["cases"]:
        name, n, k = case["name"], case["nodes"], case["keys"]
        group = [r for r in rows if r["case"] == name]
        lines.extend([f"## {name}", "", f"{n} nodes · {k:,} keys · {len(config['seeds'])} hash seeds · "
                      f"key 0 receives {case['hot_share']} of requests.", "",
                      "| Method | Uniform peak | Request peak | Mean key CV² | Model E[CV²] | "
                      "Join keys / requests | Leave keys / requests | Survivor moves¹ |",
                      "|---|---:|---:|---:|---:|---:|---:|---:|"])
        methods = [("modulo", 0), ("hrw", 0)] + [("ring", v) for v in config["virtual_nodes"]]
        for method, v in methods:
            data = [r for r in group if (r["method"], r["vnodes"]) == (method, v)]
            base = [r for r in data if r["event"] == "base"]
            expected = (n-1)/k
            if method == "ring":
                expected += (1-1/k)*(n-1)/(n*v+1)
            movement = []
            for event in ["join", "leave"]:
                events = [r for r in data if r["event"] == event]
                frac_keys = median(r["moved_keys"] / k for r in events)
                frac_demand = median(r["moved_units"] / r["total_units"] for r in events)
                movement.append(f"{frac_keys:.3f} / {frac_demand:.3f}")
            survivor = sum(r["survivor_moves"] for r in data if r["event"] != "base")
            label = f"ring × {v}" if v else method.upper()
            lines.append(f"| {label} | {span([r['key_peak'] for r in base])} | "
                         f"{span([r['demand_peak'] for r in base])} | {mean(r['key_cv2'] for r in base):.5f} | "
                         f"{expected:.5f} | {' | '.join(movement)} | {survivor:,} |")
        lines.extend(["", "¹ Sum over all seeds and both transitions. Each moved key is counted once "
                      "per transition if both endpoints belong to the surviving membership.", ""])
        cap = Fraction(config.get("headroom", "3/2"))
        lines.extend([f"### Capacity envelope · {cap} × mean", "",
                      "For each base membership, raise key 0's request share from 1/K to 100%. "
                      "The interval is closed at both ends. The last column summarizes upper endpoints "
                      "only among feasible seeds. The observations CSV gives exact fractions for all events.", "",
                      "| Method | Any feasible share | Uniform feasible | Configured share feasible | "
                      "Maximum share, median [min, max] |", "|---|---:|---:|---:|---:|"])
        for method, v in methods:
            base = [r for r in group if (r["method"], r["vnodes"], r["event"]) == (method, v, "base")]
            intervals = [(Fraction(r["hot_share_min"]), Fraction(r["hot_share_max"]))
                         for r in base if r["capacity_feasible"]]
            uniform = sum(lo <= Fraction(1, k) <= hi for lo, hi in intervals)
            configured = sum(lo <= Fraction(case["hot_share"]) <= hi for lo, hi in intervals)
            label = f"ring × {v}" if v else method.upper()
            if intervals:
                maxima = [100*hi for _, hi in intervals]
                limit = (f"{float(median(maxima)):.2f}% "
                         f"[{float(min(maxima)):.2f}%, {float(max(maxima)):.2f}%]")
            else:
                limit = "—"
            lines.append(f"| {label} | {len(intervals)}/{len(base)} | {uniform}/{len(base)} | "
                         f"{configured}/{len(base)} | {limit} |")
        lines.append("")
        if 128 in config["virtual_nodes"]:
            bases = {(r["seed"], r["method"]): r for r in group if r["event"] == "base"
                     and (r["method"] == "hrw" or (r["method"] == "ring" and r["vnodes"] == 128))}
            lines.extend(["| Seed | HRW − ring128, uniform peak | HRW − ring128, request peak |",
                          "|---:|---:|---:|"])
            wins = reversals = 0
            for seed in config["seeds"]:
                h, ring = bases[(seed, "hrw")], bases[(seed, "ring")]
                # On matching memberships totals are equal. Preserve the strict order
                # in integer units, then scale the signed difference for display.
                keys = h["peak_keys"] - ring["peak_keys"]
                units = h["peak_units"] - ring["peak_units"]
                wins += int(keys < 0)
                reversals += int(keys * units < 0)
                key_diff = n * keys / k
                demand_diff = n * units / h["total_units"]
                shown = f"{demand_diff:+.4f}"
                if units and abs(demand_diff) < 0.00005:
                    shown = f"{n*units:+d}/{h['total_units']}"
                lines.append(f"| {seed} | {key_diff:+.4f} | {shown} |")
            lines.extend(["", f"HRW had a strictly lower uniform peak on **{wins}/{len(config['seeds'])}** seeds. "
                          f"Changing the unit from keys to requests strictly reversed the ranking on "
                          f"**{reversals}/{len(config['seeds'])}** seeds. Zero differences are ties.", ""])
            if ((n, k, config["seeds"]) == (16, 4096, [11, 23, 37, 53, 71, 89, 101, 127])):
                verdict = "met" if wins >= 6 else "missed"
                lines.extend([f"The preregistered six-win uniform-placement threshold was **{verdict}**.", ""])
    return "\n".join(lines) + "\n"
