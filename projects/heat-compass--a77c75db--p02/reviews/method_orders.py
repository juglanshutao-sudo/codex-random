"""Try a one-cell corruption in every convergence/rotation row of the repaired release."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path.cwd()))
from verify import validate

def write(path,rows):
    with path.open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

project = Path.cwd()
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
    folder = Path(tmp)
    for name in ("convergence","equal_radius","stability"):
        (folder/f"{name}.csv").write_bytes((project/"results"/f"{name}.csv").read_bytes())
    validate(folder)
    rejected = 0
    for name in ("convergence","equal_radius"):
        path = folder / f"{name}.csv"
        with path.open() as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            saved = row["order"]
            row["order"] = "99"
            write(path,rows)
            if name=="convergence" and row["field"]=="axis" and row["method"]=="fd-backward" and row["n"]=="48" and row["ratio"]==rows[0]["ratio"]:
                cli = subprocess.run([sys.executable, "verify.py", str(folder)],capture_output=True,text=True)
                print("mutated fd-backward N=48 CLI exit code",cli.returncode)
                print(cli.stderr.rstrip())
                assert cli.returncode == 1
            try:
                validate(folder)
            except ValueError:
                rejected += 1
            else:
                raise AssertionError((name,row))
            row["order"] = saved
        write(path,rows)
    print("rejected all",rejected,"separate one-cell order corruptions, including blank coarsest cells")
    validate(folder)
