"""Use GDAL's AAIGrid reader to verify the published DEM and provenance rasters."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    env = dict(os.environ, GDAL_PAM_ENABLED="NO")
    with tempfile.TemporaryDirectory() as scratch:
        bundle = Path(scratch, "mosaic")
        args = [sys.executable, ROOT/"seam.py", "-o", bundle, ROOT/"examples/west.asc",
                ROOT/"examples/east.asc"]
        strict = subprocess.run(args, capture_output=True, text=True)
        assert strict.returncode == 2 and not bundle.exists()
        subprocess.run([*args, "--policy", "first"], check=True, capture_output=True)
        result = {"gdal": subprocess.check_output(["gdalinfo","--version"],text=True).strip(),
                  "first_attempt": strict.stderr.strip(), "layers": {}}
        for name in ("dem","source","coverage"):
            path = bundle/f"{name}.asc"
            info = json.loads(subprocess.check_output(["gdalinfo","-json",path],env=env))
            assert info["size"] == [24,16]
            assert info["geoTransform"] == [0,1,0,16,0,-1]
            cells = subprocess.check_output(["gdal_translate","-q","-of","XYZ",path,"/vsistdout/"],
                                            text=True,env=env).splitlines()
            heights = [int(float(line.split()[2])) for line in cells]
            assert len(heights) == 384
            serialized = "".join(" ".join(map(str,heights[i:i+24]))+"\n" for i in range(0,384,24))
            result["layers"][name] = {
                "size": info["size"], "geotransform": info["geoTransform"],
                "nodata": info["bands"][0]["noDataValue"], "range": [min(heights),max(heights)],
                "canonical_sha256": hashlib.sha256(serialized.encode()).hexdigest(),
            }
            if name == "dem":
                assert result["layers"][name]["canonical_sha256"] == json.loads(
                    (ROOT/"evidence/terrain.json").read_text())["north_first_ascii_sha256"]
            elif name == "source":
                assert heights[2*24+10] == 1 and heights[8*24+11] == 2
            else:
                assert heights.count(2) == 62 and heights.count(1) == 322
        print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
