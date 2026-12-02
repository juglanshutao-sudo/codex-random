"""Replay the V1 conditions. Times depend on Python and hardware."""
import json
import platform
from time import perf_counter

from checker import verify
from formats import check_table, read_json
from solver import solve


def measure(label, table):
    start = perf_counter()
    proof, stats = solve(table)
    solved = perf_counter()
    verify(table, proof)
    end = perf_counter()
    return {"case": label, "words": len(table),
            "codepoints": sum(map(len, table.values())), **stats,
            "cert_bytes_utf8": len((json.dumps(proof, ensure_ascii=False, indent=2) + "\n").encode()),
            "verdict": proof["verdict"], "solve_ms": round(1000*(solved-start), 3),
            "check_ms": round(1000*(end-solved), 3)}


if __name__ == "__main__":
    records = []
    for name in ("fado", "seven", "delayed"):
        records.append(measure(name, check_table(read_json(f"examples/{name}.json"))))
    for size in (24, 64, 160, 320):
        # Prefix-nested words growing up to a unique terminal symbol;
        # all start with z, every pending suffix contains only a's.
        table = {str(i): "z" + "a"*i for i in range(size)}
        records.append(measure(f"nested-{size}", table))
    print(json.dumps({"python": platform.python_version(), "cases": records}, indent=2))
