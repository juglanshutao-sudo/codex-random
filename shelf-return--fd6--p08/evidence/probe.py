"""V0: test the physical placement rule with a brute-force choice of anchors."""
import itertools


def longest_by_enumeration(keys):
    for size in range(len(keys), -1, -1):
        for indices in itertools.combinations(range(len(keys)), size):
            kept = [keys[i] for i in indices]
            if kept == sorted(kept):
                return indices


def probe(keys):
    shelf = list(range(len(keys)))
    target = sorted(shelf, key=keys.__getitem__)
    keep = longest_by_enumeration(keys)
    moves = []
    successor = None
    for book in reversed(target):
        if book not in keep:
            shelf.remove(book)
            shelf.insert(len(shelf) if successor is None else shelf.index(successor), book)
            moves.append((book, successor))
        successor = book
    assert shelf == target
    return keep, moves


if __name__ == "__main__":
    for keys in [(4, 0, 1, 2, 3), (2, 1, 2, 1)]:
        print("keys", keys, "anchors and (barcode,before)", probe(keys))
    count = 0
    for n in range(8):
        for keys in itertools.product(range(3), repeat=n):
            probe(keys)
            count += 1
    print("stable target reached for", count, "shelves of length 0–7 over three filing ranks")
    a, b = "0.123456789012345671", "0.123456789012345672"
    print("binary float falsely ties close class decimals:", float(a) == float(b))
