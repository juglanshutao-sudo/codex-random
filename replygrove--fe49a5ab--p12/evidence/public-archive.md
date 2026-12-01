# Public archive replay

On 2026-12-01, CPython 3.12.14 on Linux. Fetched the public Apache HTTP Server development list for January 2019, 890879 bytes. SHA-256 1ce90c090e4dac13a7dab16070eaddfb4495fea77884b05323442d6073825e00. Only aggregate results are distributed with Replygrove. The offline demonstration is original.

```sh
curl -fsSL https://mail-archives.apache.org/mod_mbox/httpd-dev/201901.mbox -o /tmp/replygrove-jan.mbox
python3 -B replygrove.py /tmp/replygrove-jan.mbox --format json -o /tmp/replygrove-jan.json
python3 - <<'PY'
import json, mailbox
from contextlib import closing
path = "/tmp/replygrove-jan.mbox"
report = json.load(open("/tmp/replygrove-jan.json"))
with closing(mailbox.mbox(path, create=False)) as archive, open(path, "rb") as raw:
    assert len(archive) == len(report["sources"]) == 119
    for i, row in enumerate(report["sources"]):
        assert archive[i]["Message-ID"] == row["message_ids"][0]
        raw.seek(row["offset"])
        assert raw.readline().startswith(b"From ")
by_source = {node["source"]: node for node in report["nodes"]}
assert by_source[3]["parent"] == by_source[2]["key"]
assert by_source[6]["parent"] == by_source[5]["key"]
print(report["summary"])
PY
```

Observed 119 messages, 22 missing identifiers, 36 roots, zero issues. Two independently inspected direct replies led to the expected source records (3 → 2 and 6 → 5). The archive supplied 98 selected References parent declarations and 167 corroborating or inferred adjacent-pair observations. These counts characterize one monthly archive. They do not establish accuracy for every message in every mailbox.
