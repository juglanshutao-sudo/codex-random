"""Independent artifact checks using only trace CSVs and released ledgers."""
import csv
import gzip
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parent/"evidence/study"
rows = json.loads((root/"trials.json").read_text())
pairs = {(r["case"],r["policy"]) for r in rows}
assert len(pairs) == len(rows) == 24
events_checked = 0
for trial in rows:
    trace = (root/(trial["case"]+".csv")).read_bytes()
    raw = gzip.decompress((root/trial["ledger"]).read_bytes())
    assert hashlib.sha256(trace).hexdigest() == trial["trace_sha256"]
    assert hashlib.sha256(raw).hexdigest() == trial["ledger_sha256_uncompressed"]
    inputs = list(csv.DictReader(io.StringIO(trace.decode())))
    events = list(csv.DictReader(io.StringIO(raw.decode())))
    by_seq = sorted(int(e["seq"]) for e in events)
    assert by_seq == list(range(1, len(inputs)+1))
    assert len(events) == trial["records"]
    last = defaultdict(int)
    finish = byte_count = 0
    for e in events:
        seq, arrival, size, start, end, wait = (int(e[k]) for k in ["seq","arrival","bytes","start","end","wait"])
        assert inputs[seq-1] == {k:e[k] for k in ("arrival","flow","bytes")}
        assert start >= max(arrival, finish) and end-start == size and start-arrival == wait
        assert seq > last[e["flow"]]
        last[e["flow"]] = seq
        finish = end
        byte_count += size
    assert (byte_count, finish) == (trial["bytes"],trial["finish"])
    events_checked += len(events)
print(f"{len(rows)} trial ledgers verified; {events_checked} events; hashes, identities, FIFO, times, conservation OK")
