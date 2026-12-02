"""Post-review sensitivity experiment. Write per-model rows and signed perturbation masks to stdout."""
import csv
import random
import sys

from clock_orchard import ANCHORS, DELAY_S, SEEDS, error_metrics, fit, simulate, truth


def sign_cases(selected, plus):
    """Keep the 24 affected coordinates fixed across all three sign assignments."""
    chronological = sorted(selected)
    for variant, positive in (("positive_only", selected), ("balanced", plus),
                              ("negative_early", set(chronological[len(selected)//2:]))):
        yield variant, [(1 if i in positive else -1) if i in selected else 0
                        for i in range(len(ANCHORS))]


def cases():
    # Reviewer-specified mirrored design. Sign, selection and timing are all explicit.
    half = [1, -1, 0, 0, 1, -1, 0, 1, -1, 0] * 2
    mirror = half + half[::-1]
    selected = {i for i, value in enumerate(mirror) if value}
    positive = {i for i, value in enumerate(mirror) if value == 1}
    for name, signs in sign_cases(selected, positive):
        yield "mirror_no_jitter", "", name, signs, [truth(a) for a in ANCHORS]
    for seed in SEEDS:
        trial = dict(simulate(seed))
        selected = {i for i, row in enumerate(trial["majority"]) if row[2]}
        positive = set(random.Random(seed + 1000).sample(sorted(selected), 12))
        observed = [row[1] for row in trial["clean"]]
        for name, signs in sign_cases(selected, positive):
            yield "paired_jitter", seed, name, signs, observed


def results():
    for design, seed, name, signs, observed in cases():
        points = [(a, y + DELAY_S*s) for a, y, s in zip(ANCHORS, observed, signs)]
        mask = "".join({-1: "-", 0: ".", 1: "+"}[s] for s in signs)
        for method in ("ols", "ts"):
            model = fit(points, method)
            yield dict(design=design, seed=seed, sign_assignment=name, method=method,
                       sign_mask=mask, **error_metrics(model))


if __name__ == "__main__":
    writer = csv.DictWriter(sys.stdout, fieldnames=["design", "seed", "sign_assignment", "method",
                                                   "sign_mask", "mae_ms", "offset_error_ms", "skew_ppm"],
                            lineterminator="\n")
    writer.writeheader()
    writer.writerows(results())
