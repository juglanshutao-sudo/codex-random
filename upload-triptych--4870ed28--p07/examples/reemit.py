"""Re-emit the demo manifest with dpkg in a clean working directory."""
from pathlib import Path
import subprocess

samples = Path(__file__).resolve().parent
out = subprocess.run(
    ["dpkg-genchanges", "-b", "-u" + str(samples / "clean")],
    cwd=samples / "source", check=True, stdout=subprocess.PIPE)
expected = next((samples / "clean").glob("*.changes")).read_bytes()
if out.stdout != expected:
    raise SystemExit("dpkg-genchanges output differs from the stored manifest")
print("dpkg-genchanges reproduced the stored manifest byte for byte")
