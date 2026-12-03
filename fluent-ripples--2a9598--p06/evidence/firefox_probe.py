"""Replay a controlled brand rename against the bundled Mozilla FTL excerpts."""
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ripples

with TemporaryDirectory() as tmp:
    base = Path(tmp)
    for side in ("old", "new"):
        shutil.copytree(ROOT / "examples/firefox", base / side)
    brand = base / "new/brand.ftl"
    original = brand.read_text(encoding="utf-8")
    assert original.count("= Firefox") == 1
    brand.write_text(original.replace("= Firefox", "= Review Build"), encoding="utf-8")
    report = ripples.compare(base / "old", base / "new")
    ripples.save_report(base / "snapshot.json", report)
    shutil.rmtree(base / "old")
    shutil.rmtree(base / "new")
    reopened = ripples.open_report(base / "snapshot.json")
    print(ripples.display(reopened, source="-brand-short-name", side="new", paths=3))
