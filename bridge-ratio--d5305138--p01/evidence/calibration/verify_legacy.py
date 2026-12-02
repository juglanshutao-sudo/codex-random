"""Rerun V1 in temporary directories, leaving all frozen baseline files intact."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory(dir=Path(__file__).parent) as d:
    for cmd,path in [("case","examples/divider.json"),("study","protocol.json")]:
        subprocess.run([sys.executable,"-m","bridge_ratio",cmd,path,"--out",d],check=True,stdout=subprocess.DEVNULL)
        for old in sorted((Path("evidence")/cmd).iterdir()):
            assert old.read_bytes()==(Path(d)/old.name).read_bytes(),old
            print("MATCH",old)
