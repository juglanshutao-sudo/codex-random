"""Perform the roster workflow through independent CLI processes."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    history = json.loads((HERE / "examples" / "roster.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "roster.db"
        def cli(command, *args, code=0):
            proc = subprocess.run([sys.executable,"-B",str(HERE / "branch_array.py"),command,
                                   str(db),*args],text=True,capture_output=True)
            assert proc.returncode == code, proc.stderr
            return json.loads(proc.stdout if code == 0 else proc.stderr)

        for event in history[:3]:
            print(json.dumps(cli("apply",json.dumps(event))))
        print(json.dumps(cli("bases","desk","floor")))
        report = cli("preview","day","desk","floor")
        assert report["conflicts"] == [dict(start=1,stop=3,base=[2,2],left=[5,5],right=[4,6])]
        print(json.dumps(report))
        failed = cli("apply",json.dumps({**history[-1],"resolve":[]}),code=3)
        assert failed["conflicts"] == report["conflicts"]
        print(json.dumps(failed))
        print(json.dumps(cli("apply",json.dumps(history[-1]))))
        print(json.dumps(cli("graph")))
        print(json.dumps(cli("show","final")))
        assert cli("export") == history
        print(json.dumps(dict(export_matches_original=True)))


if __name__ == "__main__":
    main()
