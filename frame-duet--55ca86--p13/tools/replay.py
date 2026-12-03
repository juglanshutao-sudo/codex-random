"""Render and verify a read-edit-write session into an output directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def main(dest):
    dest.mkdir(parents=True, exist_ok=True)
    def run(*args):
        got = subprocess.run([sys.executable, str(ROOT/"duet.py"), *map(str,args)],
                             check=True, capture_output=True)
        return json.loads(got.stdout)
    schema = ROOT/"examples/score-v1.json"
    raw = ROOT/"examples/pocket.score"
    frames = run("inspect",schema,raw,"--chunk",1)
    objects = [fr["value"] for fr in frames]
    objects[0]["body"]["title"] = "Celesta".encode().hex()
    objects[1]["body"]["notes"].pop()
    edited = dest/"edited-values.json"
    edited.write_text(json.dumps(objects,indent=2)+"\n")
    out = dest/"edited.score"
    run("encode",schema,edited,out)
    reopened = run("inspect",schema,out,"--chunk",2)
    assert reopened[0]["value"]["body"]["size"] == 7
    assert reopened[1]["value"]["body"]["count"] == 2
    assert [v["value"]["vendor"] for v in reopened] == ["e7","a5","80"]
    real = ROOT/"data/presets.phdr"
    presets = run("inspect",ROOT/"examples/sf2-phdr.json",real,"--values","--chunk",3)
    with tempfile.TemporaryDirectory() as tmp:
        vals = Path(tmp)/"presets.json"
        vals.write_text(json.dumps(presets))
        rebuilt = Path(tmp)/"presets.phdr"
        run("encode",ROOT/"examples/sf2-phdr.json",vals,rebuilt)
        assert rebuilt.read_bytes()==real.read_bytes()
    result = {"before_hex":raw.read_bytes().hex(), "after_hex":out.read_bytes().hex(),
              "reopened": [v["value"] for v in reopened], "real_preset_roundtrips":len(presets)}
    (dest/"edit-session.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__ == "__main__":
    if len(sys.argv)!=2:
        sys.exit("usage: python3 tools/replay.py OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]))
