"""V0. Does preserving an impulse apex reduce reconstruction error?"""
import json

from curve_budget import Series


def main():
    series = Series(range(17), [int(i == 3) for i in range(17)])
    witnesses = {"uniform": [0,4,8,12,16], "apex": [0,3,8,12,16],
                 "bracketed": [0,2,3,4,16]}
    print(json.dumps({name: {"indices": idx, "apex_retained": 3 in idx, **series.scores(idx)}
                      for name, idx in witnesses.items()}, indent=2))


if __name__ == "__main__":
    main()
