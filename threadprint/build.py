"""Assemble the offline workshop using Python's standard library."""
from pathlib import Path

root = Path(__file__).resolve().parent
src = root / "src"
shell = (src / "shell.html").read_text(encoding="utf-8")
styles = (src / "style.css").read_text(encoding="utf-8")
scripts = []
for name in ("solver", "specimens", "board", "export", "app"):
    code = (src / f"{name}.js").read_text(encoding="utf-8")
    if "</script" in code.lower():
        raise ValueError(f"Unexpected inline-script terminator in {name}")
    scripts.append(f'<script id="code-{name}">\n{code}\n</script>')
output = shell.replace("/* STYLES */", styles).replace("<!-- SCRIPTS -->", "\n".join(scripts))
(root / "index.html").write_text(output, encoding="utf-8")
print(f"index.html · {len(output.encode('utf-8')):,} bytes")
