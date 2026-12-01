"""V0. Can References reveal absent generations a last-parent index loses?"""
from contextlib import closing
import mailbox
from pathlib import Path
import re

path = Path(__file__).resolve().parents[1] / "examples/field-notes.mbox"
with closing(mailbox.mbox(path, create=False)) as box:
    chain = re.findall(r"<[^>]+>", box[0]["References"])
    message = box[0]["Message-ID"]
    known = {item["Message-ID"] for item in box}
print("last-only edge:", chain[-1], "->", message)
for parent, child in zip(chain, chain[1:] + [message]):
    print("chain edge:", parent, "->", child)
print("observed missing identifiers:", sorted(set(chain) - known))
assert len(chain) == 3 and set(chain) - known == {"<gap@field.invalid>"}
