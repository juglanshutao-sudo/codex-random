"""Capture the public CLI result for the reviewer's edited saved score."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory(dir=root) as folder:
    source = Path(folder)/"saved.json"
    bundle = Path(folder)/"out"
    score = json.loads((root/"demo/source.json").read_text())
    score["shift"] = 5
    source.write_text(json.dumps(score))
    for command in [["check",source],["build",source,bundle]]:
        result = subprocess.run([sys.executable,"-B",str(root/"phrasebook.py"),*command],
                                text=True,capture_output=True)
        print(command[0], result.returncode, (result.stdout+result.stderr).strip())
    print("output_created",bundle.exists())
