"""Verify the full, unmodified Fountain reference download without redistributing it."""
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scene_eighths import build

if len(sys.argv) != 2:
    raise SystemExit("usage: python3 evidence/check_sample.py path/to/Brick-and-Steel.fountain")
source = Path(sys.argv[1]).read_bytes()
digest = hashlib.sha256(source).hexdigest()
assert digest == "38d51ad8307f46493835d395f76840ba9f93ad7e38d2a51a52a8455ce431c1b1", digest
report, _ = build(source.decode("utf-8-sig"))
actual = [(s["source_line"], s["rows"], s["eighths"]) for s in report["scenes"]]
expected = [(13,39,6), (53,19,3), (69,10,2), (80,15,3), (95,9,2), (105,27,4), (129,17,3), (144,18,3)]
assert actual == expected, actual
print(f"{len(source)} bytes, {len(actual)} scenes, {report['physical_pages']} pages, "
      f"{report['scene_rows']} scene rows, {report['sum_scene_eighths']}/8 in strips")
