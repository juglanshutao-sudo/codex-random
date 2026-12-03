"""Run three hash-pinned official inputs in memory, without distributing their text."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from weigh import audit, read_item, ItemError

BASE = "https://www.imsglobal.org/question/qtiv2p1/examples/items/"
FIXTURES = {
    "choice.xml": ("5fb42eab2f2eca12d337785081d1a3d817b1f9eef07399060ddf6a1f77df7070", {"0": 3, "1": 1}),
    "choice_multiple.xml": ("d66db8a5f148a812d794a716a27435bbafa0e746158154d52a1a831b242f65b5", {"0": 60, "1": 3, "2": 1}),
    "choice_multiple_chocolade.xml": ("fe8928c5cd117e32537349b50e3146ec1ce911a979c6fc6ffe3dca0fa9831a0b", None),
}
for name, (digest, distribution) in FIXTURES.items():
    with urlopen(BASE + name, timeout=20) as stream:
        data = stream.read(512 * 1024 + 1)
    assert hashlib.sha256(data).hexdigest() == digest, f"upstream changed: {name}"
    record = {"url": BASE + name, "sha256": digest, "bytes": len(data)}
    try:
        report = audit(read_item(data), show=0)
    except ItemError as err:
        assert distribution is None and "模板" in str(err), err
        record["rejected"] = str(err)
    else:
        scores = {group["score"]: group["count"] for group in report["score_distribution"]}
        assert distribution == scores, scores
        record.update(total=report["legal_responses"], scores=scores, template=report["template"])
    print(json.dumps(record, ensure_ascii=False))
