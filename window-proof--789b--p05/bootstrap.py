"""Allow a local pydicom installation shipped with Slicer in the lab."""
import importlib.util
from pathlib import Path
import runpy
import sys

if importlib.util.find_spec("pydicom") is None:
    for package in sorted(Path("/opt/slicer").glob("*/lib/Python/lib/python*/site-packages/pydicom")):
        sys.path.append(str(package.parent))
        break

if __name__ == "__main__":
    module = {"sample": "phantom", "render": "render", "verify": "verify"}.get(
        sys.argv[1] if len(sys.argv) > 1 else "")
    if not module:
        sys.exit("Window Proof | sample OUTPUT.dcm | render INPUT.dcm OUTPUT_DIR [options] | verify")
    del sys.argv[1]
    runpy.run_module(module, run_name="__main__")
