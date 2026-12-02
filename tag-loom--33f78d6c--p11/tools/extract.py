"""Rebuild the main corpus from three pinned GovInfo XML downloads.

Usage: python tools/extract.py XML_DIR OUTPUT_DIR
Input names: part1226.xml, part1234.xml, part1236.xml
"""
from pathlib import Path
import hashlib
import json
import re
import sys
from xml.etree import ElementTree as ET

LABELS = {1226: "disposition", 1234: "facilities", 1236: "digitization"}
SECTIONS = {
    1226: {10:[0], 12:[0], 14:[1,2,3,4], 16:[0,1], 18:[0,1,2,3,4,5],
           20:[0,1,3,5,6,7,8,9], 22:[0], 24:[0,2,4,5], 26:[0,7,9,11,13,15,16]},
    1234: {10:[0,5,7,8,14,16,21,22], 12:[1,5,6,8,9,10], 14:[0,7,8],
           20:[0,1,2,3,4], 22:[0,1,2,3,7,9], 24:[0,1,2,3,5,6],
           30:[0,1,2,3], 32:[1,3,4,7,10], 34:[1,2]},
    1236: {40:[1,3,4,5,9], 41:[1,7,31,32,34,35,37,38,42], 42:[1,3,4,7,8,11,12,13],
           44:[0,3,5,7,8,11,15,23,24], 46:[2,4,5,10,12,13,14,27,28],
           48:[0,1,2,4,5,7], 50:[2,5,8,11,12], 52:[0,1,2,3,4,5],
           54:[0,2,4,7,8,9,10], 56:[0,1,3,4,6,7,9,13]}
}
HOLDOUT = {1226:{16,20,22}, 1234:{20,24,32}, 1236:{41,52}}
SHA = {
    1226: "78c855e6810bcab12c84b2719c3ef955b96ffbdae0c16232bfb24cf42fb81e94", 1234: "f4b8f5131934cd5cdd69fd0780f95c9bafb443608164de5986bcb18a009d329a", 1236: "843dfadd69a6065daf772df9887ce08a45c8d74fbbabb2baf0f3ce22d92fba8c"
}
if __name__ == "__main__":
    directory, out = map(Path, sys.argv[1:])
    rows = {"train": [], "holdout": []}
    for part, sections in SECTIONS.items():
        data = (directory / f"part{part}.xml").read_bytes()
        if hashlib.sha256(data).hexdigest() != SHA[part]:
            raise SystemExit(f"Source checksum mismatch for part {part}")
        for block in ET.fromstring(data).findall(".//SECTION"):
            sec = int(block.findtext("SECTNO").split(".")[-1])
            if sec not in sections:
                continue
            group = f"36cfr-{part}.{sec}"
            paras = block.findall("P")
            for i in sections[sec]:
                body = " ".join("".join(paras[i].itertext()).split())
                body = re.sub(r"^\([A-Za-z0-9]+\)\s*", "", body)
                key = "holdout" if sec in HOLDOUT[part] else "train"
                source = f"2024 CFR title 36 vol. 3 § {part}.{sec}, XML paragraph {i+1}"
                rows[key].append({"id": f"{group}-p{i+1}", "group":group, "label":LABELS[part],
                                  "source":source, "text":body})
    out.mkdir(parents=True, exist_ok=True)
    for key, items in rows.items():
        (out / f"{key}.jsonl").write_text("".join(json.dumps(item,ensure_ascii=False)+"\n" for item in items),
                                          encoding="utf-8")
