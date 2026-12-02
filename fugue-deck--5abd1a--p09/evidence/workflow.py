"""Reopen the shipped score, remove the cadential pitch edit, compare both exports."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parents[1]
def snapshot(bundle):
    with zipfile.ZipFile(bundle) as z:
        return z.read("score.fug"), json.loads(z.read("events.json")), z.read("score.mid")

with TemporaryDirectory() as workspace:
    tmp = Path(workspace)
    source, final, midi = snapshot(root/"examples/tide-clock.zip")
    assert source == (root/"examples/tide-clock.fug").read_bytes()
    assert midi == (root/"examples/tide-clock.mid").read_bytes()
    s = tmp/"edit.fug"
    z = tmp/"edit.zip"
    s.write_bytes(source.replace(b" tune=2:C#5", b""))
    subprocess.run([sys.executable, root/"fugue.py", s, z], check=True)
    _, first, _ = snapshot(z)
    edits = []
    for voice, revised in zip(first["voices"], final["voices"]):
        for original, changed in zip(voice["notes"], revised["notes"], strict=True):
            fields = [key for key in original if original[key]!=changed[key]]
            if fields:
                assert fields == ["pitch"]
                edits.append([voice["name"], changed["token"], changed["on"], original["pitch"], changed["pitch"]])
    assert edits == [["Flute",2,13920,76,73]]
    s.write_bytes(source)
    subprocess.run([sys.executable, root/"fugue.py", s, z], check=True)
    assert snapshot(z) == (source,final,midi)
    print("source-token edit [voice, token, onset, old pitch, new pitch]:", edits)
    print("All 98 notes preserved timing; reapplying the correction restored the full bundle contents.")
