#!/usr/bin/env python3
"""Replay the bundled real collection in a fresh copy of a media library."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

PROJECT = Path(__file__).resolve().parent


def run(scene, media, *args, code=0):
    ret = subprocess.run([sys.executable, "-B", str(PROJECT / "rehome.py"), str(scene),
                          "--root", str(media), *map(str, args)], text=True, capture_output=True)
    if ret.returncode != code:
        raise RuntimeError(ret.stderr or ret.stdout)
    return json.loads(ret.stdout)


def diff(a, b, path=""):
    if type(a) is not type(b):
        return [path]
    if isinstance(a, dict) and a.keys() == b.keys():
        return [p for k in a for p in diff(a[k], b[k], f"{path}/{k}")]
    if isinstance(a, list) and len(a) == len(b):
        return [p for i, (x, y) in enumerate(zip(a, b)) for p in diff(x, y, f"{path}/{i}")]
    return [path] if a != b else []


def replay(sandbox):
    collection = PROJECT / "native/menu-export.json"
    rules = json.loads((PROJECT / "sample-rules.json").read_text())
    media = sandbox / "new disk" / "节目素材"
    shutil.copytree(PROJECT / "samples/media", media)
    for rule in rules["bindings"] + rules["mappings"]:
        rel = Path(rule["new"]).relative_to("samples/media")
        rule["new"] = str(media / rel)
    config = sandbox / "rules.json"
    config.write_text(json.dumps(rules), encoding="utf8")
    output = sandbox / "fixed.json"
    original_bytes = collection.read_bytes()
    preview = run(collection, media, code=3)
    assert (preview["changed"], preview["unresolved"]) == (1, 2)
    result = run(collection, media, "--config", config, "--output", output)
    assert (result["changed"], result["unresolved"]) == (3, 0)
    expected = [entry["pointer"] for entry in result["entries"] if "new" in entry]
    before = json.loads(original_bytes)
    actual = diff(before, json.loads(output.read_bytes()))
    assert set(actual) == set(expected) and len(actual) == 3
    again = sandbox / "reopened.json"
    reopened = run(output, media, "--config", config, "--output", again)
    assert (reopened["changed"], reopened["unresolved"]) == (0, 0)
    assert output.read_bytes() == again.read_bytes() and original_bytes == collection.read_bytes()
    # Simulate a new episode: additional input with a Unicode path and a new media root.
    ep2 = sandbox / "episode2"
    ep2.mkdir()
    bumper = ep2 / "片尾.png"
    shutil.copyfile(media / "teal/title.png", bumper)
    extra = {"id": "image_source", "name": "End slate", "settings": {"file": "Z:/stage/片尾.png"}}
    extended = json.loads(output.read_bytes())
    extended["sources"].append(extra)
    extended_input = sandbox / "extended.json"
    extended_input.write_text(json.dumps(extended), encoding="utf8")
    added = run(extended_input, media, "--root", ep2, "--config", config)
    assert added["changed"] == 1 and added["unresolved"] == 0
    assert added["entries"][-1]["new"] == str(bumper)
    print(json.dumps({
        "native_input_sha256": hashlib.sha256(original_bytes).hexdigest(),
        "unbound_preview": {"counts": preview["counts"], "unresolved": preview["unresolved"]},
        "confirmed": result["counts"],
        "all_json_differences": actual,
        "second_pass": {"changed": reopened["changed"], "byte_identical": True},
        "added_episode_with_second_root": {"changed": added["changed"], "status": added["entries"][-1]["status"]},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="obs-rehome-demo-") as directory:
        replay(Path(directory))
