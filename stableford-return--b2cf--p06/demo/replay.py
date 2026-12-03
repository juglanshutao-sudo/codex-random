"""Execute a fresh review in a temporary directory and print the actual CLI session."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import shlex
import subprocess
import sys

base = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    for name in ("course.csv", "cards.csv"):
        shutil.copyfile(base/"samples"/name, Path(tmp)/name)

    def run(*args, expected=0):
        print("$ python3 stableford.py", shlex.join(args))
        result = subprocess.run([sys.executable, str(base/"stableford.py"), *args], cwd=tmp,
                                capture_output=True, text=True)
        print(result.stdout + result.stderr, end="")
        if result.returncode != expected:
            sys.exit(f"unexpected exit {result.returncode}")
        print(f"[exit {result.returncode}]\n")

    run("build","course.csv","cards.csv","review.zip")
    run("show","review.zip")
    run("show","review.zip","--table","issues")
    run("show","review.zip","--table","holes","--player","Table1")
    run("export","review.zip","holes.csv","committee-holes.csv")
    run("build","course.csv","cards.csv","review.zip",expected=1)
    bad = Path(tmp)/"bad.csv"
    bad.write_bytes((Path(tmp)/"cards.csv").read_bytes().replace(b"PU,0",b"0,0",1))
    print("# bad.csv contains numeric zero instead of a pickup at Table1 hole 2.")
    run("build","course.csv","bad.csv","rejected.zip",expected=1)
    if (Path(tmp)/"rejected.zip").exists():
        sys.exit("unexpected output after rejected import")
