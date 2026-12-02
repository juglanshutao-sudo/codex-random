"""Post-protocol sensitivity over all integer origins of a fixed-width clock."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

from seams import CONDITIONS, generate, metrics, partition, score, write_rows


def phase_scores(streams, width):
    """Move each event once, updating pair counts at its clock-boundary crossing."""
    if width < 1:
        raise ValueError("clock width must be positive")
    crossings = defaultdict(list)
    buckets = Counter()
    cells = Counter()
    truth_pairs = predicted_pairs = true_positives = 0
    gap_counts = Counter()
    for user, (events, labels) in enumerate(streams):
        gap_counts.update(score(labels, partition(events, "gap", width)))
        truths = Counter()
        for event, label in zip(events, labels, strict=True):
            bucket, remainder = divmod(event.time, width)
            truth_pairs += truths[label]
            predicted_pairs += buckets[user, bucket]
            true_positives += cells[user, bucket, label]
            truths[label] += 1
            buckets[user, bucket] += 1
            cells[user, bucket, label] += 1
            if remainder:
                crossings[width - remainder].append((user, bucket, label))
    gap = metrics(gap_counts)["pair_f1"]
    for phase in range(width):
        for user, bucket, label in crossings[phase]:
            buckets[user, bucket] -= 1
            cells[user, bucket, label] -= 1
            predicted_pairs += buckets[user, bucket + 1] - buckets[user, bucket]
            true_positives += cells[user, bucket + 1, label] - cells[user, bucket, label]
            buckets[user, bucket + 1] += 1
            cells[user, bucket + 1, label] += 1
        denominator = truth_pairs + predicted_pairs
        clock = 2 * true_positives / denominator if denominator else 1.0
        yield gap - clock


def sweep(directory):
    directory.mkdir(parents=True, exist_ok=True)
    summary, seeds = [], []
    for condition, settings in CONDITIONS.items():
        profiles = []
        for seed in range(24):
            gains = list(phase_scores(generate(seed, *settings), 1800))
            profiles.append(gains)
            seeds.append(dict(condition=condition, seed=seed, minimum=min(gains),
                              argmin=gains.index(min(gains)), maximum=max(gains),
                              argmax=gains.index(max(gains)), mean=fmean(gains),
                              **{f"phase_{p}": gains[p] for p in (0, 450, 900, 1350)}))
        for phase, gains in enumerate(zip(*profiles)):
            summary.append(dict(condition=condition, phase=phase, mean_delta=fmean(gains)))
    write_rows(directory / "phase-summary.csv", summary)
    write_rows(directory / "phase-seeds.csv", seeds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    sweep(parser.parse_args().directory)
