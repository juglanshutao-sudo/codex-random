"""Check navigation independently using iiif-prezi3 before and after rebinding."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from iiif_prezi3 import Manifest


def navigation(node, canvases):
    key = node["id"].rsplit("/", 1)[-1]
    result = [(key, node["label"]["en"][0])]
    for child in node["items"]:
        if child["type"] == "Range":
            result.extend(navigation(child, canvases))
        else:
            assert child["type"] == "Canvas"
            canvas = canvases[child["id"]]
            ann = canvas["annotations"][0]["items"][0]
            assert ann["target"] == canvas["id"]
            leaf = canvas["id"].rsplit("/", 1)[-1]
            result.append((key, leaf, ann["body"]["value"].splitlines()[0]))
    return result


root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    folder = Path(work)
    source = folder / "source"
    shutil.copytree(root / "example", source)
    inventory = source / "inventory.json"
    data = json.loads(inventory.read_text())
    structures = []
    for name in ("original", "rebound"):
        if name == "rebound":
            for page in data["pages"]:
                page["order"] = 4 - page["order"]
            inventory.write_text(json.dumps(data))
        output = folder / name
        subprocess.run(
            [
                sys.executable,
                str(root / "folio.py"),
                "build",
                str(inventory),
                str(output),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        doc = Manifest.model_validate_json(
            (output / "manifest.json").read_bytes()
        ).model_dump(mode="json", by_alias=True, exclude_none=True)
        canvases = {c["id"]: c for c in doc["items"]}
        refs = navigation(doc["structures"][0], canvases)
        assert refs == [
            ("observations", "Observations"),
            ("east-pier", "East pier"),
            ("east-pier", "a-recto", "06:20   East pier"),
            ("east-pier", "a-verso", "11:45   East pier"),
            ("west-pier", "West pier"),
            ("west-pier", "b-recto", "17:10   West pier"),
        ]
        order = [key.rsplit("/", 1)[-1] for key in canvases]
        assert order == (
            ["a-recto", "a-verso", "b-recto"]
            if name == "original"
            else ["b-recto", "a-verso", "a-recto"]
        )
        print(name, order, "range -> canvas -> text:", refs)
        structures.append(doc["structures"])
    assert structures[0] == structures[1]
    print("Range IDs, membership and labels are identical after rebinding")
