"""Exercise the public commands. No external packages or network."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check(args, status, marker, stdin=""):
    run = subprocess.run([sys.executable, "stop.py", *args], input=stdin, capture_output=True, text=True)
    output = run.stdout + run.stderr
    assert run.returncode == status and marker in output, (args, run.returncode, output)
    print(f"exit={status}  {' '.join(args[:3])}  {marker}")


check(["table","1","1"],0,"末张强收")
check(["table","3","1"],0,"最优=1/2")
check(["table","5","6"],2,"需要")
check(["table","101","3"],2,"需要")
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp)/"deck.json"
    path.write_text(json.dumps({"k":1,"deck":[1,1]}))
    check(["replay",str(path)],2,"每个一次")
check(["play","5","2","--seed","48"],0,"第 1 张收下","q\na\n")
check(["play","1","1"],0,"命中")
check(["play","5","2"],2,"输入已结束")
check(["replay","examples/n5-optimal-only.json"],0,"逐时在第 4 张选中全局第 2 名，命中")
