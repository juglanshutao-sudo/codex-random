"""Independent exact complete/rank-loss control: categorical calendar, iid cells."""
import json
from fractions import Fraction


def iid_information(switch, deleted):
    groups = [[int(t >= s) for i, s in enumerate(switch)
               if (i, t) not in deleted] for t in range(1, 6)]
    return sum((Fraction(sum(g) * (len(g) - sum(g)), len(g))
                for g in groups if g), Fraction())


if __name__ == "__main__":
    switch = [2, 3, 4, 5]
    witness = {(0, 2), (0, 3), (1, 3), (3, 4)}
    print(json.dumps({name: str(iid_information(switch, lost))
                      for name, lost in {"complete": set(), "confounded": witness,
                                         "period1_absent": {(i, 1) for i in range(4)}}.items()},
                     indent=2))
