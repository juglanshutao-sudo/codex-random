"""Check the complete PDF text for both independent dense-score fixtures."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("repository", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
project = next(args.repository.resolve().glob("fence-echo*--p11"))
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
fixture_dir = Path(__file__).resolve().parent / "inputs"
env = dict(os.environ, MPLCONFIGDIR=str(out / "font-cache"), PYTHONDONTWRITEBYTECODE="1")
for name, node_pages, cue_pages, count in [("river", [2], [1], 2), ("north-quarry", [2, 3, 4], [5, 6], 6)]:
    path = fixture_dir / (name + ".json")
    expected = json.loads(path.read_text())
    pdf = out / (name + ".pdf")
    subprocess.run([sys.executable, "make_score.py", "--score", path, "--out", pdf],
                   check=True, cwd=project, env=env)
    pages = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True).rstrip("\n\f").split("\f")
    assert len(pages) == count
    actual = []
    for no in node_pages:
        for row in pages[no - 1].splitlines():
            columns = row.split()
            if len(columns) == 6 and columns[0].isdigit():
                assert int(columns[0]) == len(actual) + 1
                actual.append(list(map(float, columns[1:])))
    assert actual == expected["path"], f"{name} printed coordinates do not match JSON"
    all_cues = " ".join(" ".join(pages[i - 1].split()) for i in cue_pages)
    end = 0
    for when, cue in expected["guide"]:
        text = f"{when:.2f} s {cue}"
        start = all_cues.find(text, end)
        assert start >= end, (name, when)
        end = start + len(text)
    for no, page in enumerate(pages, 1):
        assert f"SHEET {no} OF {count}" in page, (name, no)
    subprocess.run(["pdftoppm", "-png", "-scale-to", "1070", pdf, out / name], check=True)
    print(f"{name} — {count} sheets, {len(actual)} ordered time-plus-coordinate rows, "
          f"{len(expected['guide'])} complete timed cues")
