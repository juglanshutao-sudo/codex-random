"""Recompute search work from named comparison jobs, with no external dependencies."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stock import read_job, search


def job(boards, parts, kerf):
    return {"unit": "mm", "kerf": kerf, "stock": [
        dict(id=f"B{i:02d}", length=length, left_trim=left, right_trim=right)
        for i, (length, left, right) in enumerate(boards)],
        "parts": [dict(id=f"P{i}", length=length, count=count) for i,(length,count) in enumerate(parts)]}


def cases():
    return {
        "equal-stock": job([(100,0,0)]*20, [(48,10)], 3),
        "greedy-trap": job([(10,0,0)]*3, [(6,1),(5,1),(3,1),(2,3)], 0),
        "window-frame": json.loads((ROOT/"examples/window-frame.json").read_text()),
        "equal-usable-different-raw": job([(100,0,0)]*8 + [(104,4,0)]*8 + [(104,0,4)]*3,
                                                [(48,10)], 3),
        "mixed-exact-fill": job([(100,0,0)]*5+[(106,4,0)]*4+[(120,0,7)]*2,
                                [(48,6),(49,3),(56,2)], 3),
        "near-end-shortage": job([(100,0,0)]*10+[(104,4,0)]*2, [(48,13)], 3),
        "different-capacities": job([(100,0,0)]*3 + [(103,0,0)]*4 + [(110,3,4)]*3,
                                    [(50,12)], 3),
    }


def bench(version):
    results = {}
    for name, data in cases().items():
        parsed = read_job(data)
        best, report = search(parsed, 100000, version=version)
        results[name] = {**report, "objective": None if best is None else
                         [sum(parsed.boards[i].length for i,_ in best), len(best)]}
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("version", type=int, choices=[1,2,3])
    args = p.parse_args()
    print(json.dumps(bench(args.version), indent=2))
