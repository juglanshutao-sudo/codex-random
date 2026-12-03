"""Exercise export, reopening, explanations and rejection via fresh CLI processes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def cli(*arguments, expect=0):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "forge.py"), *map(str, arguments)],
                            capture_output=True, text=True, cwd=ROOT)
    if result.returncode != expect:
        raise RuntimeError(f"{arguments}: {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result.stdout.strip() or result.stderr.strip()


def main():
    print(sys.version.splitlines()[0])
    with TemporaryDirectory(prefix="overlap-forge-") as directory:
        temp = Path(directory)
        certificate = temp / "report.json"
        for name in ("chain", "budget", "containment", "shortlex"):
            original = ROOT / "examples" / (name + ".json")
            cli("run", original, "-o", certificate)
            checked = json.loads(cli("verify", certificate, "--against", original))
            print(name, json.dumps(checked, sort_keys=True))
            if name in ("chain", "budget"):
                published = ROOT / "evidence" / (name + "-report.json")
                assert certificate.read_bytes() == published.read_bytes()
                print("byte-identical export", hashlib.sha256(certificate.read_bytes()).hexdigest())
                print(cli("explain", certificate, "--against", original))

        edited = json.loads((ROOT / "examples" / "chain.json").read_text())
        edited["words"] = ["bbbbbb"]
        changed = temp / "edited.json"
        changed.write_text(json.dumps(edited))
        cli("run", changed, "-o", certificate)
        cli("verify", certificate, "--against", changed)
        rep = json.loads(certificate.read_text())
        assert rep["queries"][0]["end"] == "a"
        print("edited word bbbbbb -> a")
        print("wrong original", cli("verify", certificate, "--against", "examples/chain.json", expect=2))
        rep["rounds"][-1]["visits"].pop()
        certificate.write_text(json.dumps(rep))
        print("missing peak", cli("verify", certificate, expect=2))
        print("write over input", cli("run", changed, "-o", changed, expect=2))
        changed.write_text('{"alphabet":[],"alphabet":["a"],"equations":[]}')
        print("duplicate key", cli("run", changed, expect=2))
        changed.write_text('{"alphabet":["a"],"equations":[["ab","b"]]}')
        print("unknown symbol", cli("run", changed, expect=2))


if __name__ == "__main__":
    main()
