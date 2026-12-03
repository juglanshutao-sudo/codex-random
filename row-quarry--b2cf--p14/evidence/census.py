"""Count every fixed-C row and compare independently with the published cardinality."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from solver import solve

if __name__ == "__main__":
    result = solve(12,{0:0},{},"full",10000,3000000)
    sizes = Counter(c["orbit_size"] for c in result["candidates"])
    total = sum(size*count for size,count in sizes.items())
    assert result["status"] == "exhausted"
    assert result["raw_witnesses"] == 3856
    assert total == 12*3856
    print(json.dumps(dict(fixed_C=result["raw_witnesses"],all_starts=total,
                          classes=len(result["candidates"]),orbit_size_to_count=sizes,
                          prefix_nodes=result["prefix_nodes"]),indent=2))
