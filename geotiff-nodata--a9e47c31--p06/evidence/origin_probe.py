"""Compare GDAL's reported envelope for equivalent center and corner headers."""
import json
import subprocess
import tempfile
from pathlib import Path


def probe():
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for form, origin in [("center", "740002.5"), ("corner", "740000")]:
            path = Path(tmp, f"{form}.asc")
            path.write_text(f"ncols 2\nnrows 2\nxll{form} {origin}\n"
                            f"yll{form} {origin}\ncellsize 5\nNODATA_value -9\n1 2\n3 -9\n")
            info = json.loads(subprocess.check_output(["gdalinfo", "-json", path]))
            results[form] = info["geoTransform"]
        assert results["center"] == results["corner"] == [740000, 5, 0, 740010, 0, -5]
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    probe()
