"""从空临时目录运行公开命令，打印实际输出。"""
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory

entry = Path(__file__).resolve().parents[1] / "divide.py"
with TemporaryDirectory(dir=entry.parent) as tmp:
    for args in (
        ["sample", "quote.json"],
        ["solve", "quote.json", "--out", "deed.json"],
        ["replay", "deed.json", "--against", "quote.json", "--step", "1"],
        ["shift", "quote.json", "Bob", "B", "A", "5", "--out", "revised.json"],
        ["solve", "revised.json", "--out", "revised-deed.json"],
        ["replay", "revised-deed.json", "--against", "revised.json"],
    ):
        print("$ python3 divide.py", *args, flush=True)
        run([sys.executable, "-B", entry, *args], cwd=tmp, check=True)
        print(flush=True)
