"""Regenerate raw results, compare published evidence, and replay teaching cases."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
from audit import audit
from branch_audit import branch_audit
from levels_audit import evaluate


def call(*args, stdin=""):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True, input=stdin).stdout


def main():
    if not __debug__:
        raise SystemExit("请使用默认断言设置运行")
    frozen_sha = "e32ef6d9bfd44c8e04ba005737429d71aaf47f6af41ae597902a89788f54576d"
    assert sha256((ROOT/"evidence/v1/paired.csv").read_bytes()).hexdigest()==frozen_sha
    print("V1 5754560de39499d832dcf0f36e2d5d7ddbc594a3 paired.csv verified:",frozen_sha)
    with TemporaryDirectory() as tmp:
        for version, run in (("v1",audit),("v2",evaluate),("v3",branch_audit)):
            out=Path(tmp)/version
            run(out)
            for file in sorted(out.iterdir()):
                reference = ROOT/"evidence"/version/file.name
                assert reference.read_bytes() == file.read_bytes(), reference
            print(version, len(list(out.iterdir())), "files match regenerated counts / exhibits")
        saved=ROOT/"evidence/v3"
        for file in sorted(saved.glob("*.json")):
            trace=call("stop.py","replay",str(file))
            assert trace==(file.with_suffix(".txt")).read_text(),file
        print(len(list(saved.glob("*.json"))), "witness traces matched")
        coach=call("stop.py","play","5","2","--seed","48","--coach",stdin="p\na\n")
        assert coach==(saved/"coach.txt").read_text() and "条件胜率损失" in coach
    call("boundary.py")
    print("Public input boundaries, blind-play coaching and early EOF passed")
    for key in ("demo","review"):
        path=json.loads((ROOT/"project.json").read_text())[key]
        assert (ROOT/path).is_file()


if __name__ == '__main__':
    main()
