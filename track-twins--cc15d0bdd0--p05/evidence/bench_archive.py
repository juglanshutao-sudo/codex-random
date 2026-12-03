"""Compare archive builds on measured and deterministic workloads (Linux, lxml)."""
import argparse
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter

from lxml import etree


def synthesise(path, count):
    base = datetime(2024, 1, 1)
    with path.open("w") as out:
        out.write('<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2">\n')
        out.write("<Placemark><gx:MultiTrack>\n")
        for first in range(0, count, 10000):
            span = range(first, min(first + 10000, count))
            out.write("<gx:Track>\n")
            for i in span:
                out.write(f"<when>{(base + timedelta(seconds=i)).isoformat()}Z</when>\n")
            for i in span:
                out.write(f"<gx:coord>10.{i:06d} 60.{i:06d}</gx:coord>\n")
            out.write("</gx:Track>\n")
        out.write("</gx:MultiTrack></Placemark></kml>\n")


def inspect(source, result):
    # libxml2/XPath reads the original KML and exported GPX independently.
    k = {"k": "http://www.opengis.net/kml/2.2", "x": "http://www.google.com/kml/ext/2.2"}
    g = {"g": "http://www.topografix.com/GPX/1/1"}
    kml = etree.parse(str(source))
    gpx = etree.parse(str(result / "track.gpx"))
    segments = gpx.xpath("//g:trk/g:trkseg", namespaces=g)
    tracks = kml.xpath("//x:Track", namespaces=k)
    audit = json.loads((result / "audit.json").read_bytes())
    digest = hashlib.sha256()
    count = 0
    for j, (left, right) in enumerate(zip(tracks, segments, strict=True), 1):
        times = left.xpath("k:when", namespaces=k)
        coords = left.xpath("x:coord", namespaces=k)
        points = right.xpath("g:trkpt", namespaces=g)
        rows = audit["tracks"][j-1]["rows"]
        for i, (t, c, point, row) in enumerate(zip(times, coords, points, rows, strict=True), 1):
            expected = [t.text, *c.text.split()[:2]]
            values = [point.findtext("g:time", namespaces=g), point.get("lon"), point.get("lat")]
            assert values == expected
            assert row["output"] == [1, j, i]
            assert (row["when"]["line"], row["coord"]["line"]) == (t.sourceline, c.sourceline)
            digest.update(("|".join(values) + "\n").encode())
            count += 1
    with (result / "audit.json").open("rb") as stream:
        audit_digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"points": count, "segments": len(segments), "point_sequence_sha256": digest.hexdigest(),
            "audit_sha256": audit_digest}


def measure(tool, source, dest):
    start = perf_counter()
    with subprocess.Popen([sys.executable, "-B", str(tool), str(source), str(dest)],
                          stdout=subprocess.DEVNULL) as proc:
        _, status, usage = os.wait4(proc.pid, 0)
        proc.returncode = os.waitstatus_to_exitcode(status)
        if proc.returncode:
            raise RuntimeError(f"converter exited {proc.returncode}")
    elapsed = perf_counter() - start
    stats = {"seconds": round(elapsed, 4), "max_rss_kib": usage.ru_maxrss,
             "gpx_bytes": (dest / "track.gpx").stat().st_size,
             "audit_bytes": (dest / "audit.json").stat().st_size}
    return stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--baseline", type=Path)
    p.add_argument("--real", type=Path, default=Path("fixtures/edge705-excerpt.kml"))
    p.add_argument("--points", type=int, default=50000)
    p.add_argument("--repeats", type=int, default=3)
    args = p.parse_args()
    if not 1 <= args.points <= 999999 or args.repeats < 1:
        p.error("points must be 1..999999 and repeats must be positive")
    tools = {"candidate": args.candidate}
    if args.baseline:
        tools["baseline"] = args.baseline
    report = {"python": platform.python_version(), "libxml": etree.LIBXML_VERSION, "platform": platform.platform(),
              "build_sha256": {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in tools.items()},
              "workloads": {}}
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        large = root / "generated.kml"
        synthesise(large, args.points)
        for source in (args.real, large):
            measured = {"source_bytes": source.stat().st_size, "runs": {}}
            report["workloads"][source.name] = measured
            expected = None
            for turn in range(args.repeats):
                order = list(tools) if turn % 2 == 0 else list(reversed(tools))
                for key in order:
                    dest = root / "result"
                    stats = measure(tools[key], source, dest)
                    measured["runs"].setdefault(key, []).append(stats)
                    # Verify every result using the same independent parse path.
                    checked = json.loads(subprocess.check_output(
                        [sys.executable, __file__, "--verify-output", str(source), str(dest)]))
                    if expected is not None:
                        assert checked == expected
                    expected = checked
                    shutil.rmtree(dest)
            measured["independent_check"] = expected
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--verify-output":
        print(json.dumps(inspect(Path(sys.argv[2]), Path(sys.argv[3]))))
    else:
        main()
