"""Audit a pinned public export or import fixture without redistributing its text."""
import argparse
import hashlib
import io
import json
import sys
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stitches import audit

SAMPLES = {
    "export": (
        "https://raw.githubusercontent.com/maxprograms-com/TMXValidator/"
        "9f3eb41098526efba64eea2c65d4add5ff35ea7b/tmxvalidator_es.tmx",
        "72c7f522ddc9720e48da01469b564ab51ddc0541db3d8bfb0bebed15778d8ba4",
        {"pass": 35}, 0,
    ),
    "import": (
        "https://raw.githubusercontent.com/heartsome/translationstudio8/"
        "078b5dfe74d1cfec49f98efc8f98fca282951570/test/"
        "net.heartsome.cat.ts.test/testFiles/ImportTMXTest.tmx",
        "ebb0e5b85ec7c7a1cb690720b3413a679da1de272d17238dab4461f5c41e22bf",
        {"review": 199, "pass": 115}, 1546,
    ),
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", choices=SAMPLES)
    parser.add_argument("--input", type=Path, help="use local copy of the pinned original")
    args = parser.parse_args()
    url, expected_sha, statuses, number_of_codes = SAMPLES[args.sample]
    if args.input:
        data = args.input.read_bytes()
    else:
        with urlopen(url, timeout=30) as response:
            data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected_sha:
        raise ValueError("上游输入内容与固定版本不符")
    records = list(audit(io.BytesIO(data)))
    result = dict(source=url, sha256=digest, bytes=len(data), pairs=len(records),
                  languages=dict(Counter(f"{r['source_lang']}→{r['target_lang']}" for r in records)),
                  statuses=dict(Counter(r["status"] for r in records)),
                  codes=dict(Counter(c["tag"] for r in records for side in ("source_codes","target_codes")
                                     for c in r[side])),
                  findings=dict(Counter(f["code"] for r in records for f in r["findings"])))
    assert result["statuses"] == statuses and sum(result["codes"].values()) == number_of_codes
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
