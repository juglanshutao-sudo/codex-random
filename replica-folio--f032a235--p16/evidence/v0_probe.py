"""Minimal experiment: deleted anchor X still carries concurrent children."""
from itertools import permutations

# ID, predecessor/target, scalar (None means observed delete), logical time.
OPS = (
    ("seed1", "", "甲", 1), ("seed2", "seed1", "乙", 2),
    ("west1", "seed2", "西", 3), ("east1", "seed2", "东", 3),
    ("del1", "seed2", None, 3),
)


def project(delivery):
    arrived = dict((op[0], op) for op in delivery)
    def walk(anchor):
        inserts = sorted((op for op in arrived.values()
                          if op[1] == anchor and op[2] is not None),
                         key=lambda op: (op[3], op[0]), reverse=True)
        return "".join(("" if any(d[2] is None and d[1] == op[0]
                                  for d in arrived.values()) else op[2])
                       + walk(op[0]) for op in inserts)
    return walk("")


if __name__ == "__main__":
    count = 0
    for order in permutations(OPS):
        assert project(order + order[:2]) == "甲西东"
        count += 1
    print(f"pass: {count} delivery orders; repeated packets; removed anchor; 甲西东")
