"""Confirm that the upstream AST preserves a cross-file reference inside a variant."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor"))
from fluent.syntax import FluentParser, ast

files = {
    "brands.ftl": "-brand = Harbor\n",
    "panel.ftl": "panel =\n    .label = { $n ->\n        [one] Solo\n       *[other] { -brand }\n    }\n",
    "window.ftl": "title = { panel.label }\n",
}
parser = FluentParser(with_spans=True)
parsed = {name: parser.parse(source).body[0] for name, source in files.items()}
branch = parsed["panel.ftl"].attributes[0].value.elements[0].expression.variants[1]
term = branch.value.elements[0].expression
caller = parsed["window.ftl"].value.elements[0].expression
assert isinstance(parsed["brands.ftl"], ast.Term)
assert isinstance(term, ast.TermReference) and term.id.name == "brand"
assert isinstance(caller, ast.MessageReference) and caller.attribute.name == "label"
assert files["panel.ftl"][term.span.start:term.span.end] == "-brand"
print("title -> panel.label -> -brand")
print("variant =", branch.key.name, "| term reference span =", term.span.start, term.span.end)
print("line =", files["panel.ftl"][:term.span.start].count("\n") + 1)
