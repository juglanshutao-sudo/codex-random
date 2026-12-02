"""V0: compare the entire denoted language with a permutation oracle."""
from itertools import permutations, product
from pq import Impossible, group, initial, reduce_tree


def frontiers(node):
    if node.kind == "L":
        return {(next(iter(node.ids)),)}
    children = node.children
    directions = permutations(range(len(children))) if node.kind == "P" else (
        tuple(range(len(children))), tuple(reversed(range(len(children))))
    )
    pieces = [frontiers(c) for c in children]
    return {sum(parts, ()) for direction in directions
            for parts in product(*(pieces[i] for i in direction))}


def interval(order, card):
    hits = [i for i, item in enumerate(order) if item in card]
    return not hits or hits[-1] - hits[0] + 1 == len(hits)


def check(name, tree, cards):
    allowed = frontiers(tree)
    counts = [len(allowed)]
    for card in cards:
        allowed = {order for order in allowed if interval(order, card)}
        try:
            tree = reduce_tree(tree, card)
            represented = frontiers(tree)
            assert tree.count() == len(represented)
        except Impossible:
            represented = set()
        assert allowed == represented, (name, card, allowed ^ represented)
        counts.append(len(allowed))
        if not allowed:
            break
    print(f"{name}: " + " -> ".join(map(str, counts)))
    return counts


def main():
    a,b,c,d,e,f = [initial(x) for x in "ABCDEF"]
    assert check("triangle", initial("ABCD"), ["AB", "BC", "CA"]) == [24, 12, 4, 0]
    two = group("P", [group("P", [a,b,c]), group("P", [d,e,f])])
    check("both boundary children", two, ["ACDF"])
    line = group("Q", [a,b,c,d])
    assert check("empty hole inside Q", line, ["AC"]) == [2, 0]
    reverse = group("Q", [group("Q", [b,a]),c,d])
    assert check("reverse required at contact", reverse, ["BC"]) == [4, 2]
    print("All frontier sets and counts match.")


if __name__ == "__main__":
    main()
