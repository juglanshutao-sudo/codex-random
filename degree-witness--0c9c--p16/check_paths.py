"""Public CLI regression test for aliased input/outputs."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

cli = Path(__file__).with_name("witness.py")
original = (cli.parent / "examples/loom.json").read_bytes()
with tempfile.TemporaryDirectory() as directory:
    for first, second in [(0,1),(0,2),(1,2)]:
        for link in [os.link, os.symlink]:
            root = Path(directory) / f"{first}-{second}-{link.__name__}"
            root.mkdir()
            paths = [root / s for s in ["input","proof","sheet"]]
            for i,p in enumerate(paths):
                if i != second:
                    p.write_bytes(original if i == 0 else b"old output")
            link(paths[first],paths[second])
            before = [p.read_bytes() for p in paths]
            result = subprocess.run([sys.executable,"-B",cli,paths[0],"-o",paths[1],"--sheet",paths[2]],
                                    capture_output=True)
            assert result.returncode and b"distinct" in result.stderr
            assert [p.read_bytes() for p in paths] == before
    # A second output that cannot be staged must preserve the first output.
    root = Path(directory)
    case, cert = root / "case", root / "certificate"
    case.write_bytes(original)
    cert.write_bytes(b"existing certificate")
    result = subprocess.run([sys.executable,"-B",cli,case,"-o",cert,"--sheet",root/"absent"/"sheet"],
                            capture_output=True)
    assert result.returncode and cert.read_bytes() == b"existing certificate"
print("DW-1: all three path pairs × hard/symbolic links rejected; every byte preserved.")
print("Unavailable sheet destination: existing certificate preserved.")
