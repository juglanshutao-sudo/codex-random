"""生成两份契据，在第三种固定估值下重开对照，再找出申报价不确定时的达标区间。"""
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory(dir=root) as temp:
    work = Path(temp)
    copyfile(root / "examples/outside.json", work / "outside.json")
    for args in (
        ["sample", "original.json"],
        ["shift", "original.json", "Bob", "B", "A", "5", "--out", "revised.json"],
        ["solve", "original.json", "--out", "deed-0.json"],
        ["solve", "revised.json", "--out", "deed-5.json"],
        ["compare", "deed-0.json", "deed-5.json", "--basis", "outside.json", "--out", "comparison.json"],
        ["report", "comparison.json", "--item", "B"],
        ["scan", "original.json", "Bob", "B", "A", "--limit", "8", "--floor", "67", "--out", "sensitivity.json"],
        ["report", "sensitivity.json", "--point", "5"],
    ):
        print("$ python3 -B divide.py", *args, flush=True)
        subprocess.run([sys.executable, "-B", root / "divide.py", *args], cwd=work, check=True)
        print(flush=True)
