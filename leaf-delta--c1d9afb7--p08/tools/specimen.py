"""Produce the two exhibition-catalogue snapshots and their offline audit reports."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

CLI = Path(__file__).resolve().parents[1] / "leafdelta.py"


def put(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode("utf-8"))


def make_trees(work):
    before = work / "intake"
    after = work / "catalogued"
    before.mkdir()
    for name, data in {
        "藏品/图版-01.txt": "Plate 01 | accession A-311 | 1936\n",
        "藏品/索引.tsv": "id\ttitle\nA-311\t未题\n",
        "借展/旧标签.txt": "纸本 / 38 x 25 cm\n",
        "恒温库/展签副本.txt": "纸本 / 38 x 25 cm\n",
        "恒温库/恒温记录.csv": "day,celsius\n1,19.2\n2,19.1\n",
        "授权/条款.txt": "Reference material, clearance required.\n",
        "底片袋/说明.txt": "roll F / exposure 4\n",
        "底片袋/清单.tsv": "F04\tframe 12\n",
        "内部草稿.txt": "Checklist, superseded\n",
    }.items():
        put(before, name, data)
    (before / "当期索引").symlink_to("藏品/索引.tsv")
    shutil.copytree(before, after, symlinks=True)
    (after / "藏品/图版-01.txt").rename(after / "藏品/A-311.txt")
    put(after, "藏品/索引.tsv", "id\ttitle\nA-311\t水边\n")
    (after / "借展/旧标签.txt").rename(after / "借展/新标签.txt")
    (after / "底片袋").rename(after / "已编目底片")
    (after / "内部草稿.txt").unlink()
    (after / "当期索引").unlink()
    (after / "当期索引").symlink_to("藏品/A-311.txt")
    shutil.copyfile(after / "授权/条款.txt", after / "借展/授权副本.txt")
    put(after, "新入藏/说明.txt", "Intake 02 / accession A-312\n")
    (after / "待补图").mkdir()
    return before, after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new or empty output directory")
    dest = parser.parse_args().output
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        parser.error("output directory must be empty")
    with TemporaryDirectory() as tmp:
        before, after = make_trees(Path(tmp))
        cmd = [sys.executable, "-B", str(CLI)]
        first = dest / "intake.json"
        second = dest / "catalogued.json"
        subprocess.run([*cmd, "scan", before, first], check=True)
        subprocess.run([*cmd, "scan", after, second], check=True)
        for output, options in [("difference.txt", []), ("difference.json", ["--json"])]:
            with (dest / output).open("wb") as stream:
                subprocess.run([*cmd, "diff", first, second, *options], stdout=stream, check=True)


if __name__ == "__main__":
    main()
