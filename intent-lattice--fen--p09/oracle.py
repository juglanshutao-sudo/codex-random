"""Small-context reference using object-subset intersections and literal set order."""
from itertools import combinations


def concept_pairs(attributes, rows):
    """Return (extent positions, intent positions) independently of the bitset engine."""
    universe = frozenset(range(len(attributes)))
    positions = range(len(rows))
    row_sets = [frozenset(i for i, v in enumerate(row) if v) for row in rows]
    intents = set()
    for count in range(len(rows) + 1):
        for group in combinations(positions, count):
            intent = universe.intersection(*(row_sets[j] for j in group))
            intents.add(intent)
    return {(frozenset(j for j in positions if intent <= row_sets[j]), intent)
            for intent in intents}


def hasse(pairs):
    intents = [intent for _, intent in pairs]
    return {(a, b) for a in intents for b in intents
            if a < b and not any(a < middle < b for middle in intents)}


if __name__ == "__main__":
    attributes = ("red", "round", "solid")
    rows = ((1, 0, 1), (0, 1, 1), (0, 0, 1))
    concepts = concept_pairs(attributes, rows)
    for extent, intent in sorted(concepts, key=lambda pair: sorted(pair[1])):
        print(sorted(extent), [attributes[i] for i in sorted(intent)])
    print("covers", len(hasse(concepts)))
