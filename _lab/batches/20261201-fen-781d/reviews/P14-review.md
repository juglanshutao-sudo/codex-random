# P14 independent acceptance review

Reviewer /root/p01, independent of the author. Frozen full candidate `0691e3a41984d8e45c045590420e6c407a382ad5`. Read README, label definitions, model and CLI implementation. Ran on Linux with CPython 3.12.14 from the snapshot. Wrote models and SQLite books to temporary directories.

## Training, OOD behavior and retained decisions

Seven bundled tests passed. Followed the train → evaluate → review → show → edit → reopen → reset workflow, using distinct CLI processes. The example train/calibration split generated logical SHA-256 f804d791e8d0bbe7a177c0c20246c06304ca9668549f9a7e8723855e1db50985 with nine accepted calibration passages. Evaluation matched evidence/test-v1.json in every field (4/22 accepted and correct, ten of ten out-of-scope segments rejected). The 4/4 precision is descriptive of this small acceptance set. Replayed the external gettext evaluation against local catalogues and compared its parsed JSON to the archive.

Extended visitors.txt with three new inputs: Japanese railway prose, a mixed Spanish/Portuguese sentence, and digits, punctuation and emoji. The first two example suggestions were en and fr. All three new passages were withheld for poor fit, the last also for insufficient letters. Independently checked every exported raw-source slice and SHA-256 against a UTF-8 file including CRLF separators. Each row carried the trained model's identity and score breakdown. Moved original input and model aside and reopened the notebook. Two competing CLI edit processes both appended a revision; subsequent reset restored the original rejection, left all three revisions, and preserved the machine's evidence.

## Open P14-R1 · valid Unicode JSON Lines cannot be read

The documented input is UTF-8 JSON Lines. `model.documents` reads the whole file and calls str.splitlines(). That operation treats Unicode line and paragraph separator characters as record boundaries even inside a valid JSON string. Appending a literal U+2028 and some text to the first example training passage reproduced exit 2, with “Unterminated string”. Ordinary per-line JSON parsing accepted all 15 records. Valid multilingual prose copied from typesetting programs can contain these separators; the same text serialized using ASCII escaping works.

```python
import json
from pathlib import Path
rows = [json.loads(line) for line in Path("examples/train.jsonl").open()]
rows[0]["passages"][0] += "\u2028Next line of this paragraph."
with Path("/tmp/folio-unicode.jsonl").open("w", encoding="utf-8") as out:
    for row in rows:
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
```

Run `python3 folio.py train /tmp/folio-unicode.jsonl examples/calibration.jsonl /tmp/folio-new-model.json` with a new model path. Owner /root/p14. Iterate the UTF-8 input file by physical lines, and test literal U+2028, U+2029 or U+0085 inside a passage. Existing training and held-out data should reproduce their previous outputs. The ordinary workflow passed. Final acceptance awaits the valid-input correction and a fresh independent replay.
