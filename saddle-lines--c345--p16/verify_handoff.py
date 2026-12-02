"""CLI regressions for SVG coordinates, whole-directory publication and numeric arguments."""
from contextlib import redirect_stderr
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

import saddle


ROOT = Path(__file__).resolve().parent
NS = {"s": "http://www.w3.org/2000/svg"}
AXES = '"x":[1.00000000000000010,1.00000000000000012],"y":[0,0.00000000000000002]'


def main():
    with TemporaryDirectory() as name:
        work = Path(name)
        source = work/"input.json"

        def call(dest, *options):
            return subprocess.run([sys.executable, "-B", str(ROOT/"saddle.py"), str(source),
                                   "--out", str(dest), *options], capture_output=True, text=True)

        def make(dest, rows):
            source.write_text("{" + AXES + ',"z":' + rows + "}")
            result = call(dest, "--level=0", "--map")
            assert result.returncode == 0, result.stderr
            return ET.parse(dest/"map.svg")

        job = work/"map-job"
        svg = make(job, "[[-1,1],[-1,1]]")
        path = svg.find("s:polyline", NS).get("points")
        assert path == "382.500,540.000 382.500,126.000", path
        geo = json.loads((job/"lines.geojson").read_text())["features"]
        assert geo[0]["geometry"]["coordinates"] == [[1., 0.], [1., 2e-17]]
        cross = make(work/"cross", "[[6,-2],[-3,1]]")
        center = cross.find("s:circle", NS)
        assert (center.get("cx"), center.get("cy")) == ("486.00", "264.00")
        branches = cross.findall("s:polyline", NS)
        assert len(branches) == 2 and all("486.000,264.000" in p.get("points") for p in branches)
        print("PASS R1: vertical line x=382.500 inside [175.500,589.500]; both critical branches meet marker at (486,264)")

        def hashes(directory):
            return {f.name: sha256(f.read_bytes()).hexdigest() for f in directory.iterdir()}

        before = hashes(job)
        blocked = call(job, "--level=200")
        assert blocked.returncode == 2 and hashes(job) == before
        (job/"user.txt").write_text("field diary")
        user_files = hashes(job)
        assert call(job, "--level=200").returncode == 2 and hashes(job) == user_files
        empty = work/"empty"
        empty.mkdir()
        assert call(empty, "--level=200").returncode == 0
        assert set(hashes(empty)) == {"lines.geojson", "cells.json"}
        assert not json.loads((empty/"lines.geojson").read_text())["features"]

        # Fail the second JSON write after the SVG and the previous JSON exist in staging.
        failure_dest = work/"interrupted"
        failure_dest.mkdir()
        original_dump = saddle.dump

        def fail_second(path, data):
            if path.name == "cells.json":
                raise OSError("simulated write error")
            original_dump(path, data)

        argv = ["saddle.py", str(source), "--out", str(failure_dest), "--level=0", "--map"]
        with patch.object(sys, "argv", argv), patch.object(saddle, "dump", fail_second), redirect_stderr(io.StringIO()) as err:
            try:
                saddle.main()
            except SystemExit as e:
                assert e.code == 2 and "simulated write error" in err.getvalue()
            else:
                raise AssertionError("output failure should prevent publication")
        assert not list(failure_dest.iterdir()) and not list(work.glob(".saddle-*"))
        print("PASS R2: second job rejected; original bundle and unrelated file preserved; clean empty-directory retry; no partial files after write failure")

        for bad in ("ocean", "NaN", "Infinity", "1e9999"):
            r = call(work/"bad", "--level="+bad)
            assert r.returncode == 2 and "finite decimal" in r.stderr and "Traceback" not in r.stderr
        for bad in ("0", "-1", "nope", "NaN"):
            r = call(work/"bad", "--level=0", "--curve-error="+bad)
            assert r.returncode == 2 and "Traceback" not in r.stderr
        source.write_text('{"z":[[6,-9],[-4,6]]}')
        limited = call(work/"bad", "--level=1", "--curve-error=1e-70")
        assert limited.returncode == 2 and "refinement limit" in limited.stderr
        assert not (work/"bad").exists()
        print("PASS R3: malformed and nonfinite levels / invalid tolerances exit 2 with usage and no traceback")


if __name__ == "__main__":
    main()
