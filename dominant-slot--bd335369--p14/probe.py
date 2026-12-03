"""V0 prefix experiment. Compare independently stuffed streams at first mismatch."""


def prefix(identifier, remote):
    logical = "0" + format(identifier, "011b") + str(int(remote))
    result = []
    previous = None
    run = 0
    for index, bit in enumerate(logical):
        if run == 5:
            previous = "1" if previous == "0" else "0"
            result.append((None, previous))
            run = 1
        result.append((index, bit))
        run = run + 1 if previous == bit else 1
        previous = bit
    return result


def main():
    pairs = [(0, False, 1, False), (0, False, 0, True), (31, True, 31, True)]
    for a, ar, b, br in pairs:
        left, right = prefix(a, ar), prefix(b, br)
        conflict = next(((tick, x, y) for tick, (x, y) in enumerate(zip(left, right))
                         if x != y), None)
        print(f"IDs={a},{b} RTR={int(ar)},{int(br)} conflict={conflict}")
        print("left:", " ".join(f"{bit}{'*' if index is None else ''}" for index, bit in left))
        if conflict:
            assert conflict[1][0] == conflict[2][0] and conflict[1][0] is not None
    assert [i for i, (index, _) in enumerate(prefix(0, False)) if index is None] == [5, 11]
    assert len(prefix(0, False)) == 15


if __name__ == "__main__":
    main()
