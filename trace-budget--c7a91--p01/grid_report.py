"""Identify directly observed, oppositely ranked grid points on the follow-up grid."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def compare(summary, plan):
    config = summary["configuration"]
    for key, plan_key in (("dim", "dimension"), ("rank", "rank"), ("seed", "seed"),
                          ("trials", "trials"), ("bootstrap", "bootstrap_draws"),
                          ("budget", "budget"), ("orientation", "orientation"), ("spikes", "spikes")):
        if config[key] != plan[plan_key]:
            raise ValueError(f"input differs from the exploratory grid plan: {key}")
    rows = sorted(summary["results"], key=lambda row: row["spike"])
    if [r["spike"] for r in rows] != plan["spikes"]:
        raise ValueError("summary is missing one or more planned grid points")
    above = [r["spike"] for r in rows if r["ratio_grid95_ci"] and r["ratio_grid95_ci"][0] > 1]
    below = [r["spike"] for r in rows if r["ratio_grid95_ci"] and r["ratio_grid95_ci"][1] < 1]
    candidates = [(b-a, a, b) for a in above for b in below if a < b]
    pair = list(min(candidates)[1:]) if candidates else None
    return dict(seed=config["seed"], trials=config["trials"], budget=config["budget"],
                orientation=config["orientation"], grid_size=len(rows),
                familywise_coverage_target=.95, above_one=above, below_one=below,
                closest_oppositely_ranked_sampled_pair=pair,
                unresolved_on_grid=[r["spike"] for r in rows
                                               if r["spike"] not in above + below],
                scope="Signs at sampled points; uniqueness, monotonicity and a continuous crossing location are untested.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    args = parser.parse_args()
    plan = json.loads((ROOT / "docs/grid-plan.json").read_text())
    try:
        comparison = compare(json.loads(args.summary.read_text()), plan)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"grid report failed: {exc}\n")
    print(json.dumps(comparison, indent=2))


if __name__ == "__main__":
    main()
