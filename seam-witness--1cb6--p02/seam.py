"""Vertical seam optimization and coordinate-based edge accounting."""
from dataclasses import dataclass

METHODS = ("backward", "forward")
FAMILIES = ("rails", "tiles", "diagonals")


def fixture(family, phase, width=32, height=24):
    """Return original grayscale values and the independent feature mask."""
    image, mask = [], []
    for y in range(height):
        pixels, features = [], []
        for x in range(width):
            if family == "rails":
                marked = (x - y // 4 + phase) % 8 < 2
                level = 198 if marked else 41
            elif family == "tiles":
                marked = ((x + phase + 3 * (y // 5)) // 6 + y // 5) % 2 == 0
                level = 187 if marked else 54
            elif family == "diagonals":
                marked = (x + y + phase) % 9 < 3
                level = 204 if marked else 47
            elif family == "stroke":
                marked = x == 1
                pixels.append(110 + 5 * y if marked else 40)
                features.append(marked)
                continue
            else:
                raise ValueError(f"Unknown fixture {family!r}")
            pixels.append(level + (13 * x + 7 * y + 11 * phase + x * y) % 19 - 9)
            features.append(marked)
        image.append(pixels)
        mask.append(features)
    return image, mask


def seam_path(image, method):
    height, width = len(image), len(image[0])
    if method not in METHODS or width < 3:
        raise ValueError("Choose a supported method and an image at least three pixels wide.")
    # Outer columns are never admissible. Ordered predecessors settle ties.
    previous = [float("inf")] * width
    parents = [[-1] * width for _ in image]
    for y, row in enumerate(image):
        current = [float("inf")] * width
        above = image[max(0, y - 1)]
        below = image[min(height - 1, y + 1)]
        for x in range(1, width - 1):
            join = abs(row[x - 1] - row[x + 1])
            base = join if method == "forward" else join + abs(below[x] - above[x])
            if not y:
                current[x] = base
                continue
            options = [(previous[x], x)]
            for source in (x - 1, x + 1):
                extra = abs(above[x] - row[source]) if method == "forward" else 0
                options.append((previous[source] + extra, source))
            best_cost, parents[y][x] = min(options, key=lambda entry: entry[0])
            current[x] = base + best_cost
        previous = current
    tail = min(range(1, width - 1), key=previous.__getitem__)
    path = [tail]
    for y in range(height - 1, 0, -1):
        path.append(parents[y][path[-1]])
    return list(reversed(path)), previous[tail]


@dataclass
class Result:
    image: list
    sources: list
    seams: list
    costs: list


def carve(image, method, count):
    if count < 0 or count > len(image[0]) - 2:
        raise ValueError("Removal must retain both outer columns.")
    pixels = [row.copy() for row in image]
    sources = [list(range(len(row))) for row in image]
    paths, costs = [], []
    for _ in range(count):
        path, cost = seam_path(pixels, method)
        paths.append([sources[y][x] for y, x in enumerate(path)])
        costs.append(cost)
        for y, x in enumerate(path):
            del pixels[y][x]
            del sources[y][x]
    return Result(pixels, sources, paths, costs)


def metrics(result, mask):
    """Each retained pair is visited once. Original y is unchanged."""
    horizontal_sum = vertical_sum = horizontal_count = vertical_count = retained = 0
    for y, row in enumerate(result.image):
        source = result.sources[y]
        for x, intensity in enumerate(row):
            retained += mask[y][source[x]]
            if x and source[x] != source[x - 1] + 1:
                horizontal_sum += abs(intensity - row[x - 1])
                horizontal_count += 1
            if y and source[x] != result.sources[y - 1][x]:
                vertical_sum += abs(intensity - result.image[y - 1][x])
                vertical_count += 1
    n_pixels = sum(map(len, result.image))
    original_features = sum(map(sum, mask))
    total = horizontal_sum + vertical_sum
    return dict(horizontal_pairs=horizontal_count, vertical_pairs=vertical_count,
                horizontal_contrast=horizontal_sum, vertical_contrast=vertical_sum,
                new_contrast=total, pixels=n_pixels, contrast_per_pixel=total / n_pixels,
                feature_original=original_features, feature_kept=retained,
                feature_survival=retained / original_features if original_features else None)
