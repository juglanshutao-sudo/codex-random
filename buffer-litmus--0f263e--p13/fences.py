"""Search interior program gaps for minimum-cardinality full-fence placements."""
from itertools import combinations

from model import check, compile_program, explore, target_values, witness


def fenced_program(doc, placement):
    selected = set(placement)
    threads = []
    for tid, code in enumerate(doc["threads"]):
        expanded = []
        for offset, instruction in enumerate(code):
            if (tid, offset) in selected:
                expanded.append(["fence"])
            expanded.append(instruction)
        threads.append(expanded)
    return {"memory": doc["memory"], "threads": threads}


def evaluate(doc, placement, desired, target, limit):
    variant = fenced_program(doc, placement)
    result = explore(compile_program(variant), "TSO", limit)
    trial = {"fences": [list(site) for site in placement], "states": len(result.parents),
             "exhaustive": result.complete}
    if target in result.outcomes:
        trial.update(status="survives", counterexample=witness(variant, "TSO", desired, result, target))
    else:
        trial["status"] = "excluded" if result.complete else "unknown"
    return trial


def diagnose(doc, desired, limit, max_trials):
    target = target_values(compile_program(doc), desired)
    check(type(max_trials) is int and max_trials > 0, "--max-trials must be positive")
    sites = [(tid, i) for tid, code in enumerate(doc["threads"])
             for i in range(1, len(code)) if ["fence"] not in (code[i-1], code[i])]
    report = {"format": "buffer-litmus/fences/1", "model": "TSO", "program": doc,
              "target": desired, "sites": [list(s) for s in sites], "state_limit": limit,
              "trial_limit": max_trials, "trials": [], "best_known": None, "minimum": None,
              "all_minimum_placements_known": False, "trial_limit_reached": False}
    lower_sizes_settled = True
    for count in range(len(sites) + 1):
        excluded, unknown, unfinished = False, False, False
        for placement in combinations(sites, count):
            if len(report["trials"]) >= max_trials:
                unfinished = True
                report["trial_limit_reached"] = True
                break
            trial = evaluate(doc, placement, desired, target, limit)
            report["trials"].append(trial)
            excluded |= trial["status"] == "excluded"
            unknown |= trial["status"] == "unknown"
        if excluded:
            report["best_known"] = count
            if lower_sizes_settled:
                report.update(status="minimum-proved", minimum=count,
                              all_minimum_placements_known=not unknown and not unfinished)
            else:
                report["status"] = "sufficient-found-minimum-unknown"
            return report
        if unfinished:
            report["status"] = "inconclusive"
            return report
        lower_sizes_settled &= not unknown
    report["status"] = "no-solution" if lower_sizes_settled else "inconclusive"
    return report


def counterexample(report, index):
    check(isinstance(report, dict) and report.get("format") == "buffer-litmus/fences/1",
          "--trial requires a fences report")
    trials = report.get("trials")
    check(isinstance(trials, list) and 0 <= index < len(trials), "trial index out of range")
    trial = trials[index]
    check(isinstance(trial, dict) and trial.get("status") == "survives",
          "trial has no surviving counterexample")
    receipt = trial.get("counterexample")
    check(isinstance(receipt, dict) and receipt.get("model") == "TSO"
          and receipt.get("outcome") == report.get("target"),
          "counterexample model or target disagrees with report")
    # Bind an extracted witness to the original program and the listed insertion sites.
    doc, positions = report.get("program"), trial.get("fences")
    compile_program(doc)
    check(isinstance(positions, list) and all(
        isinstance(s, list) and len(s) == 2 and all(type(n) is int for n in s)
        and 0 <= s[0] < len(doc["threads"]) and 0 < s[1] < len(doc["threads"][s[0]])
        for s in positions), "invalid trial fence positions")
    sites = [tuple(s) for s in positions]
    check(len(set(sites)) == len(sites), "duplicate trial fence position")
    prog = compile_program(receipt.get("program"))
    check(prog == compile_program(fenced_program(doc, sites)), "counterexample program disagrees with trial")
    target_values(prog, report.get("target"))
    return receipt
