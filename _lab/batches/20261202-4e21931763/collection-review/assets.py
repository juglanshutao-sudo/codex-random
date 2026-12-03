"""Decode the delivered media and run the CLI commands from project metadata."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
from xml.etree import ElementTree
from PIL import Image

root = Path(sys.argv[1]).resolve()
projects = sorted(root.glob("*--p??/project.json"), key=lambda f: f.parent.name[-3:])
assert len(projects) == 16
report = {"asset_counts": Counter(), "audio_seconds": {}, "cli": {}}
suffixes = {".png", ".jpg", ".jpeg", ".svg", ".pdf", ".mp3", ".wav", ".flac"}
for f in sorted(root.rglob("*")):
    ext = f.suffix.lower()
    if ext not in suffixes:
        continue
    report["asset_counts"][ext] += 1
    if ext in {".png", ".jpg", ".jpeg"}:
        with Image.open(f) as image:
            image.load()
            assert min(image.size) > 1 and image.convert("RGB").getbbox(), f
    elif ext == ".svg":
        assert ElementTree.parse(f).getroot().tag.endswith("svg")
    elif ext == ".pdf":
        info = subprocess.check_output(["pdfinfo", f], text=True)
        pages = next(line.split(":")[1] for line in info.splitlines() if line.startswith("Pages:"))
        assert int(pages) > 0, f
    else:
        raw = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", f])
        duration = float(json.loads(raw)["format"]["duration"])
        assert duration > 0
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", f, "-map", "0:a:0", "-f", "null", "-"], check=True)
        report["audio_seconds"][f.relative_to(root).as_posix()] = round(duration,3)
with tempfile.TemporaryDirectory() as output:
    def cli(f):
        m = json.loads(f.read_bytes())
        slot = f.parent.name[-3:]
        assert all(m[k] for k in ("category","title","core_mechanism","version","status","batch_id","project_id","demo","review","run"))
        assert m["project_id"] == m["batch_id"]+"-"+slot.upper()
        assert all((f.parent/m[k]).is_file() for k in ("demo", "review"))
        parts = shlex.split(m["run"])
        if "http.server" in parts:
            return None
        # Keep output files in a fresh directory, never under the unpacked project.
        for i, v in enumerate(parts):
            if v.startswith("/tmp/") or (i > 0 and parts[i-1] == "--out"):
                parts[i] = str(Path(output)/slot)
        proc = subprocess.run(parts, cwd=f.parent, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                              capture_output=True, timeout=120)
        return slot, [proc.returncode, len(proc.stdout), proc.stderr[:200].decode(errors="replace")]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(cli, projects):
            if result:
                report["cli"][result[0]] = result[1]
print(json.dumps(report, ensure_ascii=False, indent=2))
raise SystemExit(int(any(r[0] for r in report["cli"].values())))
