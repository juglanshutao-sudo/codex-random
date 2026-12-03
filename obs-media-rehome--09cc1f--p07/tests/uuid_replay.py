"""Reproduce the reviewer's swap on a native collection, then verify frozen identities."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def call(tool, args, code=0):
    result = subprocess.run([sys.executable, "-B", str(ROOT / tool), *map(str, args)],
                            text=True, capture_output=True)
    if result.returncode != code:
        raise AssertionError((result.returncode, result.stdout, result.stderr))
    return json.loads(result.stdout) if code == 0 else result.stderr.strip()


def replay(folder):
    folder.mkdir(exist_ok=True)
    orig = json.loads((ROOT / "native/menu-export.json").read_text())
    old = "/offline/shared/title.png"
    photos = {s["name"]: s for s in orig["sources"] if s["id"] == "image_source"}
    for src in photos.values():
        src["settings"]["file"] = old
    media = ROOT / "samples/media"
    first = folder / "before.json"
    second = folder / "reordered.json"
    save(first, orig)
    legacy = {"bindings": []}
    for i, src in enumerate(orig["sources"]):
        if src["name"] in photos:
            legacy["bindings"].append({"pointer": f"/sources/{i}/settings/file", "old": old,
                                       "new": str(media / src["name"].split()[0].lower() / "title.png")})
    legacy_path = folder / "legacy.json"
    save(legacy_path, legacy)
    orig["sources"].reverse()
    save(second, orig)
    err = call("rehome.py", [second, "--root", media, "--config", legacy_path,
                             "--output", folder / "unsafe.json"], 2)
    assert "UUID" in err and not (folder / "unsafe.json").exists()
    sheet = folder / "sheet.json"
    base = ["--root", media, "--sheet", sheet]
    call("review.py", ["prepare", first, *base])
    selections = json.loads(sheet.read_text())
    assert len(selections["choices"]) == 2
    for row in selections["choices"]:
        shade = row["name"].split()[0].lower()
        row["select"] = [Path(x).parent.name for x in row["candidates"]].index(shade) + 1
    save(sheet, selections)
    rules = folder / "frozen.json"
    call("review.py", ["freeze", second, *base, "--output", rules])
    output = folder / "fixed.json"
    report = call("rehome.py", [second, "--root", media, "--config", rules, "--output", output])
    final = json.loads(output.read_text())
    observed = {}
    for source in final["sources"]:
        if source["name"] in photos:
            shade = source["name"].split()[0].lower()
            path = Path(source["settings"]["file"])
            assert source["uuid"] == photos[source["name"]]["uuid"] and path == media / shade / "title.png"
            observed[source["uuid"]] = [source["name"], path.parent.name]
    repeat = call("rehome.py", [output, "--root", media, "--config", rules])
    assert repeat["changed"] == 0
    print(json.dumps({"legacy_refusal": err, "stably_relocated": observed, "identical_old": old,
                      "fixed_count": report["changed"], "repeat_changes": repeat["changed"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.save:
        replay(args.save)
    else:
        with tempfile.TemporaryDirectory() as temp:
            replay(Path(temp))
