"""Conway Life on the empty infinite plane. x increases right, y down."""
from collections import Counter

NEIGHBORS = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)


def evolve(cells):
    counts = Counter()
    for x, y in cells:
        for dx, dy in NEIGHBORS:
            counts[x + dx, y + dy] += 1
    return {cell for cell, n in counts.items() if n == 3 or (n == 2 and cell in cells)}


def canonical(cells):
    """Exact, orientation-preserving translation class of a nonempty finite state."""
    left = min(x for x, _ in cells)
    top = min(y for _, y in cells)
    return tuple(sorted((x - left, y - top) for x, y in cells)), (left, top)


def endpoints(shape, origin):
    left, top = origin
    return [[x + left, y + top] for x, y in shape]


def classify(seed, limits):
    """Check each generation before spending history or stepping past its budget."""
    seen = {}
    retained = generation = 0
    population, cells = seed.population, seed.cells
    while True:
        details = {"generation": generation, "population": population,
                   "history_shapes": len(seen), "history_cells": retained}
        if population > limits["cells"]:
            return dict(details, classification="unknown", reason="cells")
        if not cells:
            return dict(details, classification="extinct", end_cells=[])
        shape, origin = canonical(cells)
        if shape in seen:
            start, first_origin = seen[shape]
            dx, dy = origin[0] - first_origin[0], origin[1] - first_origin[1]
            period = generation - start
            if dx or dy:
                label = "spaceship"
            elif period == 1:
                label = "still_life"
            else:
                label = "oscillator"
            return dict(details, classification=label, first_generation=start, period=period,
                        displacement=[dx, dy], first_cells=endpoints(shape, first_origin),
                        end_cells=endpoints(shape, origin))
        if generation == limits["generations"]:
            return dict(details, classification="unknown", reason="generations")
        if retained + population > limits["history"]:
            return dict(details, classification="unknown", reason="history")
        seen[shape] = generation, origin
        retained += population
        cells = evolve(cells)
        population = len(cells)
        generation += 1
