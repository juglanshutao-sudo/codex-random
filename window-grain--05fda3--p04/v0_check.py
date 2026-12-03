"""Independent midpoint integration and a disk-intersection oracle for the pilot."""
import math
from itertools import combinations

import numpy as np


def small_disk_variance(points, radius):
    if not 0 < radius < 0.25:
        raise ValueError("the single-image lens formula requires 0 < r < 1/4")
    area = math.pi * radius**2
    second = len(points) * area
    for first, other in combinations(points, 2):
        dx, dy = (abs(float(a - b)) for a, b in zip(first, other))
        distance = math.hypot(min(dx, 1 - dx), min(dy, 1 - dy))
        if distance < 2 * radius:
            lens = (2 * radius**2 * math.acos(distance / (2 * radius))
                    - 0.5 * distance * math.sqrt(4 * radius**2 - distance**2))
            second += 2 * lens
    return second - (len(points) * area)**2


def midpoint_variance(points, radius, n=700):
    # Tile nine copies in Euclidean space, unlike the nearest-image lens.
    x, y = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    count = np.zeros_like(x, dtype=np.int16)
    for px, py in points:
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                count += (x - (px+i))**2 + (y - (py+j))**2 <= radius**2
    return float(count.var())


if __name__ == "__main__":
    points = np.array([(0.03, 0.23), (0.91, 0.23), (0.53, 0.72)])
    radius = 0.11
    reference = small_disk_variance(points, radius)
    estimate = midpoint_variance(points, radius)
    print(f"r={radius}, points={points.tolist()}, midpoint grid=700x700")
    print(f"lens={reference:.9f}, quadrature={estimate:.9f}, error={abs(reference-estimate):.9f}")
    if abs(reference - estimate) >= 0.001:
        raise SystemExit("error exceeds pilot threshold 0.001")
