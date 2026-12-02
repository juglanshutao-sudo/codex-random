"""Run a new author's 3-by-2 ring and inspect the actual edited, reopened PDF."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(*cmd):
    process = subprocess.run(cmd, check=True, text=True, capture_output=True,
                             env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return process.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory for proofs")
    folder = parser.parse_args().destination.absolute()
    folder.mkdir()
    manuscript = json.loads((ROOT / "room.json").read_text(encoding="utf-8"))
    manuscript["lexicon"]["器物"].append("闹钟")
    manuscript["lexicon"]["边缘"].append("表盘")
    manuscript["titles"]["2"] = "深夜校样"
    manuscript["stanzas"][0]["lines"].append("水" * 26 + "，灯灭。")
    manuscript["stanzas"] *= 2
    source, other = folder / "author.json", folder / "saved.json"
    source.write_text(json.dumps(manuscript, ensure_ascii=False, indent=2), encoding="utf-8")
    tool = [sys.executable, str(ROOT / "inventory.py")]
    run(*tool, "shift", source, other, "--by", "2")
    proof = json.loads(run(*tool, "verify", source, other, "--by", "2"))
    assert proof["forward_equal"] and proof["inverse_equal"]
    print(run(*tool, "export", other, folder / "impression", "--by", "-2", "--pdf").strip())
    run(*tool, "collate", source, other, folder / "desk.txt")
    pdf = folder / "impression/diptych.pdf"
    metadata = run("pdfinfo", pdf).splitlines()
    assert int(next(line.split()[-1] for line in metadata if line.startswith("Pages:"))) == 2
    actual = run("pdftotext", "-layout", pdf, "-")
    assert actual.count("水，灯灭。") == 4 and actual.count("闹钟") == actual.count("表盘") == 2
    assert "原3–5／副3–4　按环换词 · 器物　蓝边碗 → 闹钟" in (folder / "desk.txt").read_text(encoding="utf-8")
    print("2 A4 pages; 4 matched continuation lines; 2 clocks, 2 dials; copydesk coordinates verified.")
    print("recovered", proof["restored_sha256"])


if __name__ == "__main__":
    main()
