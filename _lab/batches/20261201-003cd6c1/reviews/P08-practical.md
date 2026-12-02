# Gesture Folio · independent training, persistence and holdout review

Reviewer `/root/review_practical`, 2026-12-02 UTC, V1. Read recognition, model I/O, SQLite, evaluation, replay, tests, protocol and documentation. CPython 3.12.14. UW ZIP was already present in the shared workspace. Commands use the project directory and an untouched copy of that ZIP.

```sh
t=$(mktemp -d)
zip=/workspace/prep003/gesture-xml.zip
sha256sum "$zip" folio.py recognizer.py
python3 -B -m unittest -v
python3 -B demo.py "$t/demo" > "$t/demo.json"
python3 -B evaluate.py "$zip" > "$t/eval.json"
python3 -B replay.py "$zip" "$t/casebook" > "$t/session.json"
cmp "$t/demo.json" evidence/demo.json
cmp "$t/eval.json" evidence/uw-results.json
cmp "$t/session.json" evidence/uw-session.json
python3 -B folio.py inspect "$t/casebook/session.db" 1
```

Eight tests passed. All three outputs matched deposited files exactly. Reopening the original and corrected models and session recovered the arrow correction, unknown delete_mark disposition and empty pending queue. The original UW model's SHA-256 fingerprint was 14398afe022d88e95c91395cbd1cd856ab59b0c3347b0cad32693b64d56544b9. With 145 samples its successor fingerprint was f342bd68458661306a3874c0865b20b48aef08d1992fe37d9e0d64d9ae1df186. The corrected stroke matched review/1. The original demo also improved an independent new-wide-turn from review to accept. A stationary stroke returned 2.

```text
c5d81282e46571d813fdcab06d67ef96c848c736922deaba5189a9658b1e43f6  UW ZIP
1f79ec275aeb90cf8f8422393ffe0d4aea8d925b8852de9f690890ea6bcf08b5  folio.py
6c191291091ba89a8359661bf717a1e1adeaab9cf2de9faad3fb5192e926ea09  recognizer.py
b655374a9861f89f0fdfb1c621416b266b949160bba103a8f639e426a29c7e12  demo.json
74a417d6bb1e651f572a7a87de7d71ca4578c0be480b521990e762fc6df6b4e1  eval.json
e65d71bf878eb6ebdaf835dd81dccaf28c5ae365541b53bfeeeae74397a286ac  session.json
```

## Raw import provenance and duplicate-ID retry

```sh
echo '[{"id":"pen","label":"line","points":[[0,0],[0,0],[1,1]]}]' | python3 -B folio.py import "$t/pen.db" -
python3 -B -c 'import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute("select points from samples").fetchone()[0])' "$t/pen.db"
echo '[{"id":"pen","label":"line","points":[[0,0],[1,1]]}]' | python3 -B folio.py import "$t/pen.db" -
python3 -B folio.py inspect "$t/casebook/session.db" 9223372036854775808
```

SQLite persisted only [[0.0,0.0],[1.0,1.0]]. The changed same-ID trace returned success and unchanged=1. Archiving an input trace and later checking whether the source sequence changed both lose the repeated coordinate. Preserve the incoming sequence through import and compare it for retries. Normalization can continue to merge adjacent duplicates during learning. Previously stored deduplicated rows cannot recover lost samples; indicate this when establishing compatibility. Oversized event ID returns an uncaught OverflowError and exit 1. Validate the integer range and return the documented CLI error.

## Holdout cost across writing speeds

I reloaded the UW model and independently grouped all held-out judgments by the speed directory in their original archive path, using the unmodified recognition function.

| Speed | Known correct | Known wrong | Known review | Unknown review |
| --- | ---: | ---: | ---: | ---: |
| Fast | 225 | 9 | 86 | 320 |
| Medium | 279 | 7 | 34 | 320 |
| Slow | 276 | 3 | 41 | 320 |

```sh
python3 -B - "$zip" "$t/casebook/before.json" <<'PY'
import sys
from collections import Counter, defaultdict
from pathlib import Path
from evaluate import dataset, outcome
from folio import load_model
from recognizer import recognize
_, held = dataset(Path(sys.argv[1]))
model, fingerprint = load_model(sys.argv[2])
counts = defaultdict(Counter)
for row in held:
    speed = row['id'].split('/')[2]
    pred = recognize(model, row['points'])['label']
    counts[speed][outcome(row['label'], pred)] += 1
print(sorted(counts.items()))
PY
```

Each speed contains 320 known and 320 unknown strokes. Fast known strokes reach 70.31% correct acceptance and need 26.88% review. Medium reaches 87.19% with 10.63% review. These differences limit extrapolation from the 81.25% aggregate and are directly relevant to the registered speed comparison. Report the strata as observations within this split. The UW original demo explicitly invites users to add a misrecognized stroke as another template. Its correction flow directly supports the demand premise. The lab evaluation establishes performance on this archive only. [UW $1 Recognizer and correction demo](https://depts.washington.edu/acelab/proj/dollar/)
