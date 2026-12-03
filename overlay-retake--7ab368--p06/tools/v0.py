"""Feasibility probe: can a renamed anchor preserve a clip safely?"""
import json
from collections import Counter

old = [("q", "Listen.", 0, 2), ("v", "1.5 metres.", 2, 4), ("a", "Again.", 4, 5), ("b", "Again.", 5, 6)]
new = [("z", "Listen."), ("v", "15 metres."), ("b", "Again."), ("a", "Again.")]
counts = Counter(row[1] for row in old)
rows = []
for identifier, line in new:
    by_id = next((x for x in old if x[0] == identifier), None)
    exact = next((x for x in old if x[1] == line and counts[line] == 1), None)
    rows.append({"text": line, "id_baseline": by_id and by_id[0], "unique_text": exact and [exact[0], exact[2], exact[3]]})
assert [row["unique_text"] for row in rows] == [["q", 0, 2], None, None, None]
print(json.dumps(rows, ensure_ascii=False, indent=2))
