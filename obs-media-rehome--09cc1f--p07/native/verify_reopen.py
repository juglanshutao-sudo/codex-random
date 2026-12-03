"""Inspect a collection opened by OBS using its source settings, decoded video and rendered images."""
import argparse
import hashlib
import io
import json
import time
from pathlib import Path

from PIL import Image

from create_fixture import NETWORK_NAME, NETWORK_URL, SOURCES
from obs_session import OBS


def pixels(data):
    with Image.open(io.BytesIO(data)) as image:
        return image.convert("RGB")


def verify(port, password, collection, repaired, destination):
    destination.mkdir(parents=True, exist_ok=True)
    expected = {s["name"]: s["settings"] for s in json.loads(repaired.read_text())["sources"]}
    obs = OBS(port, password)
    for attempt in range(100):
        try:
            current = obs.call("GetSceneCollectionList")["currentSceneCollectionName"]
            break
        except RuntimeError as err:
            if attempt == 99 or err.args[0][1].get("code") != 207:
                raise
            time.sleep(.1)
    if current != collection:
        obs.call("SetCurrentSceneCollection", sceneCollectionName=collection)
    for _ in range(50):
        if obs.call("GetSceneCollectionList")["currentSceneCollectionName"] == collection:
            break
        time.sleep(.1)
    time.sleep(1)
    report = {"obs_version": obs.call("GetVersion")["obsVersion"],
              "opened_collection": obs.call("GetSceneCollectionList")["currentSceneCollectionName"],
              "repaired_collection_sha256": hashlib.sha256(repaired.read_bytes()).hexdigest(),
              "sources": []}
    assert report["opened_collection"] == collection
    input_ids = {s["inputName"]: s["inputUuid"] for s in obs.call("GetInputList")["inputs"]}
    expected_ids = {s["name"]: s["uuid"] for s in json.loads(repaired.read_text())["sources"]}
    for name, kind, _, _ in SOURCES:
        field = "file" if kind == "image_source" else "local_file"
        actual = obs.call("GetInputSettings", inputName=name)
        assert actual["inputKind"] == kind, actual
        path = Path(actual["inputSettings"][field])
        assert str(path) == expected[name][field] and path.is_file(), path
        extracted = obs.capture(name)
        screenshot = pixels(extracted)
        assert input_ids[name] == expected_ids[name]
        entry = {"name": name, "uuid": input_ids[name], "kind": kind, "property": field, "path": str(path),
                 "frame_dimensions": list(screenshot.size)}
        if kind == "image_source":
            with Image.open(path) as card:
                rgb = card.convert("RGB")
                assert rgb.size == screenshot.size
                delta = max(abs(a-b) for a,b in zip(rgb.tobytes(), screenshot.tobytes()))
            entry["max_channel_delta"] = delta
            assert delta <= 2, (name, delta)
            (destination / (path.parent.name + "-obs.png")).write_bytes(extracted)
        else:
            hashes = set()
            for i in range(6):
                frame = obs.capture(name)
                rgb = pixels(frame)
                assert len(rgb.getcolors(192 * 108)) > 100
                hashes.add(hashlib.sha256(rgb.tobytes()).hexdigest())
                if i == 0:
                    (destination / "clip-obs.png").write_bytes(frame)
                time.sleep(.14)
            entry["distinct_decoded_frames"] = len(hashes)
            entry["media_state"] = obs.call("GetMediaInputStatus", inputName=name)["mediaState"]
            assert len(hashes) >= 2 and entry["media_state"] == "OBS_MEDIA_STATE_PLAYING"
        report["sources"].append(entry)
    network = obs.call("GetInputSettings", inputName=NETWORK_NAME)["inputSettings"]
    assert network["input"] == NETWORK_URL and network["is_local_file"] is False
    report["network"] = network
    (destination / "reopen.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--password", default="")
    p.add_argument("--collection", required=True)
    p.add_argument("--repaired", type=Path, required=True)
    p.add_argument("--destination", type=Path, required=True)
    a = p.parse_args()
    verify(a.port, a.password, a.collection, a.repaired, a.destination)
