"""Recreate committed excerpts from the pinned GITenberg plaintext."""
import hashlib
import json
import re
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(source).hexdigest() != "64dd04d805964a7c8f946072fcc8ba11d01613c8e6faf908511a28930dcb28e1":
    raise SystemExit("source checksum mismatch")
text = source.decode("ascii").replace("\r\n", "\n")
out = Path(sys.argv[2])
parts = re.split(r"(?m)^FEDERALIST No\. (\d+)[ \t]*$", text)
essays = dict(zip(map(int, parts[1::2]), parts[2::2]))
for name, groups, size in [("train",[[1,6,8,11],[10,14,37,39]],8),("held",[[7,12],[38,40]],4)]:
    docs = []
    for author, numbers in zip(["Hamilton","Madison"], groups):
        for number in numbers:
            head, body = re.split(r"To the People of the State of New York[:.]", essays[number], maxsplit=1)
            assert author.upper() in head
            body = re.split(r"(?m)^PUBLIUS\.",body)[0]
            paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", body)]
            chosen = [(i,p) for i,p in enumerate(paragraphs,1) if len(p)>=180][:size]
            docs.append({"id":f"fed-{number}", "author":author,"source_blocks":[i for i,_ in chosen],
                         "paragraphs":[p for _,p in chosen]})
    (out/(name+".json")).write_text(json.dumps(docs, indent=2)+"\n")
