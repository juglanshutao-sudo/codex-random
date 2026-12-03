"""Check that an absent rule survives under the baseline only."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, LC_ALL="C")
contact = "Pat <shared@example.org>\nSol <shared@example.org>\n"
with TemporaryDirectory() as temp:
    root = Path(temp)
    source, clean = root / "source", root / "isolated"
    for path in source, clean:
        subprocess.run(["git", "init", "-q", "--template=", str(path)], check=True, env=env)
    (source / ".mailmap").write_text("House <house@example.org> <shared@example.org>\n")
    new = root / "proposal"
    new.write_text("Sol <sol@example.org> sOl <SHARED@example.org>\n")
    outputs = []
    for path in source, clean:
        cmd = ["git", "-C", str(path), "-c", f"mailmap.file={new}", "check-mailmap", "--stdin"]
        output = subprocess.check_output(cmd, input=contact, text=True, env=env)
        outputs.append(output)
        print(path.name, *output.splitlines(), sep="\n  ")
    assert outputs == [
        "House <house@example.org>\nSol <sol@example.org>\n",
        "Pat <shared@example.org>\nSol <sol@example.org>\n",
    ]
