"""Linux benchmark. Use optional Git revision to compare historical CLI code."""
from datetime import date, timedelta
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    directory = Path(folder)
    program = root / "field_modulus.py"
    if len(sys.argv) == 2:
        rel = "projects/" + root.name + "/field_modulus.py"
        old = subprocess.check_output(["git", "-C", str(root), "show", sys.argv[1] + ":" + rel])
        program = directory / "field_modulus.py"
        program.write_bytes(old)
    file = directory / "day.sec"
    header = (root / "examples/controls.min").read_text().split("2024-02")[0]
    with file.open("w") as output:
        output.write(header)
        for j in range(86400):
            clock = f"{j // 3600:02}:{(j // 60) % 60:02}:{j % 60:02}.000"
            output.write(f"2024-02-29 {clock} 060 5400.00 300.00 400.00 500.00\n")
    wrapper = """
import resource, runpy, sys
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
except SystemExit as exc:
    if exc.code != 0:
        raise
print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, file=sys.stderr)
"""
    run = subprocess.run([sys.executable, "-c", wrapper, str(program), str(file),
                          "--f-source", "independent"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.PIPE, text=True, check=True)
    summary, max_rss = run.stderr.splitlines()
    print(json.dumps({"revision": sys.argv[1] if len(sys.argv) == 2 else "working-copy",
                      "rows": json.loads(summary)["rows"], "peak_rss_kib": int(max_rss)}))
