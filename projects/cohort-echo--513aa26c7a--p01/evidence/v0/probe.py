"""Small independently runnable check of terminal-digit arithmetic."""
from collections import Counter
import json

flat = Counter({age: 100 for age in range(101)})
rounded = Counter()
for age, count in flat.items():
    rounded[5 * ((age + 2) // 5)] += count

def whipple(counts):
    total = sum(counts[a] for a in range(23, 63))
    preferred = sum(counts[a] for a in range(25, 61, 5))
    return 500 * preferred / total

def age_one(counts):
    return Counter({age + 1: count for age, count in counts.items()})

results = {
    "age_window": [23, 62],
    "flat_whipple": whipple(flat),
    "rounded_whipple": whipple(rounded),
    "reported_first": [rounded[a] for a in range(23, 63)],
    "cohort_second": [age_one(rounded)[a] for a in range(23, 63)]
}
assert results["flat_whipple"] == 100
assert results["rounded_whipple"] == 500
assert whipple(age_one(rounded)) == 0
print(json.dumps(results, indent=2))
