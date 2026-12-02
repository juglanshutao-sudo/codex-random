"""Repeat the independent review's monotone sequence with increasing group counts."""
import json
import tracemalloc
from influence import ranking, stations

for n in (64,128,256):
    data = stations((i,i) for i in range(n))
    tracemalloc.start()
    selected = ranking(data,0)
    _,peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    # Untimed and outside the measurement: exercise all full-matrix fields.
    full = ranking(data)
    for row in full["ranking"]:
        if row["deleted"] != 0:
            del row["survivors"]
    assert full==selected
    print(json.dumps({"stations":n,"selected_peak_bytes":peak,"full_field_comparison":"equal"}))
