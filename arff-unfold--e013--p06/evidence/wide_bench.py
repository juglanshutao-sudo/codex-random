"""Linux benchmark. Run plain and gzip exports in fresh worker processes."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from unfold import convert
from verify import verify


def generate(path, width, rows):
    with path.open("w", encoding="utf-8") as f:
        f.write("@relation wide\n")
        for col in range(width):
            kind = "{idle,alarm}" if col % 8 == 0 else "numeric"
            f.write(f"@attribute f{col} {kind}\n")
        f.write("@data\n")
        for row in range(rows):
            col = (row * 73) % width
            value = "alarm" if col % 8 == 0 else str(row+1)
            f.write("{"+str(col)+" "+value+"}\n")


def worker(kind, source, dest):
    start = time.perf_counter()
    meta = convert(source, dest, compressed=kind=="gzip")
    export_time = time.perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    sizes = {f.name:f.stat().st_size for f in sorted(dest.iterdir())}
    start = time.perf_counter()
    checked = verify(source, dest)
    assert checked["rows"] == meta["rows"]
    return {"export_seconds":round(export_time, 6), "verify_seconds":round(time.perf_counter()-start, 6),
            "export_peak_rss_kib":peak, "files_bytes":sizes, "bundle_bytes":sum(sizes.values())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width", type=int, default=1024)
    p.add_argument("--rows", type=int, default=512)
    p.add_argument("--repeat", type=int, default=3)
    p.add_argument("--worker", choices=["plain","gzip"])
    p.add_argument("--source", type=Path)
    p.add_argument("--dest", type=Path)
    a = p.parse_args()
    if a.worker:
        print(json.dumps(worker(a.worker, a.source, a.dest)))
        return
    if min(a.width,a.rows,a.repeat) < 1:
        p.error("width, rows and repeat must be positive")
    if sys.platform != "linux":
        p.error("peak RSS units in this benchmark assume Linux")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        source = base/"wide.arff"
        generate(source, a.width, a.rows)
        runs = {"plain":[], "gzip":[]}
        for i in range(a.repeat):
            for kind in (["plain","gzip"] if i % 2 == 0 else ["gzip","plain"]):
                dest = base/kind
                proc = subprocess.run([sys.executable,"-B",__file__,"--worker",kind,
                                       "--source",str(source),"--dest",str(dest)],
                                      check=True, capture_output=True, text=True)
                runs[kind].append(json.loads(proc.stdout))
                shutil.rmtree(dest)
        summary = {}
        for kind, measurements in runs.items():
            summary[kind] = {key:statistics.median(m[key] for m in measurements)
                             for key in ("export_seconds","verify_seconds","export_peak_rss_kib","bundle_bytes")}
            summary[kind]["expansion_vs_input"] = round(summary[kind]["bundle_bytes"]/source.stat().st_size, 3)
        print(json.dumps({"platform":platform.platform(),"python":platform.python_version(),"width":a.width,
                          "rows":a.rows,"explicit_per_row":1,"source_bytes":source.stat().st_size,
                          "source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
                          "repeat":a.repeat,"runs":runs,"median":summary}, indent=2))


if __name__ == "__main__":
    main()
