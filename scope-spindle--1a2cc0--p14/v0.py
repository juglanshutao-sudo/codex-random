"""One fixed invoice template, with its three lookup channels exposed."""
import json
from pathlib import Path

case = json.loads((Path(__file__).parent / "examples/probe.json").read_text())
definition = {"fee": case["definition_fee"]}
caller = {"fee": case["caller_fee"], "tmp": case["caller_tmp"]}
private = {"tmp": case["private_tmp"]}
copied_scope = caller | private
for name, (argument, local, free) in {
    "lexical": (caller, private, definition),
    "textual": (copied_scope, copied_scope, copied_scope),
}.items():
    terms = [argument["tmp"], local["tmp"], free["fee"]]
    print(name, terms, "total", sum(terms))
