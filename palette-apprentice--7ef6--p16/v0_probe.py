"""Scalar V0 experiment. Kept separate from the production implementation."""
import json
from collections import Counter


def distance(left, right):
    return sum((a - b) ** 2 for a, b in zip(left, right, strict=True))


def fit(pixels, starts, frozen):
    histogram = Counter(pixels)
    centers = starts[:]
    for _ in range(20):
        groups = [[] for _ in centers]
        for rgb, count in histogram.items():
            index = min(range(len(centers)), key=lambda i: distance(rgb, centers[i]))
            groups[index].append((rgb, count))
        before = centers[:]
        for i, group in enumerate(groups):
            if i in frozen or not group:
                continue
            weight = sum(count for _, count in group)
            centers[i] = tuple(
                round(sum(rgb[c] * count for rgb, count in group) / weight)
                for c in range(3)
            )
        if centers == before:
            break
    return centers


def loss(pixels, centers):
    return sum(min(distance(rgb, center) for center in centers) for rgb in pixels)


def main():
    black, red, white = (0, 0, 0), (255, 0, 0), (255, 255, 255)
    gray20, gray80 = (20,) * 3, (80,) * 3
    exact = [black] + [red] * 9
    exact_palette = fit(exact, [red, black], set())
    weighted = [red] + [gray20] * 3 + [gray80]
    centers = fit(weighted, [red, gray20], {0})
    raw = {
        "two_color_sse": loss(exact, exact_palette),
        "locked_weighted_centers": centers,
        "mismatch_target_transfer_sse": loss([white], exact_palette),
        "mismatch_target_uniform_gray_sse": loss([white], [black, white]),
    }
    print(json.dumps(raw, indent=2))
    assert raw["two_color_sse"] == 0
    assert centers == [red, (35, 35, 35)]
    assert raw["mismatch_target_transfer_sse"] == 130050
    assert raw["mismatch_target_uniform_gray_sse"] == 0


if __name__ == "__main__":
    main()
