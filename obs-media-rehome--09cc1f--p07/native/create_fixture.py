"""Generate a scene collection inside a running isolated OBS. See native/README.md."""
import argparse
import json
import shutil
import time
from pathlib import Path

from obs_session import OBS


ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ("Amber card", "image_source", "prelude/title.png", "amber/title.png"),
    ("Teal card", "image_source", "outro/title.png", "teal/title.png"),
    ("Intro clip", "ffmpeg_source", "motion/intro.mp4", "clips/intro.mp4"),
]
NETWORK_NAME = "Network placeholder"
NETWORK_URL = "http://127.0.0.1:9/unavailable.webm?profile=remote"


def create(client, original_dir, scenes_dir, output):
    client.call("CreateSceneCollection", sceneCollectionName="Rehome Studio")
    time.sleep(.5)
    scene = client.call("GetCurrentProgramScene")["currentProgramSceneName"]
    for name, kind, old_rel, new_rel in SOURCES:
        old = original_dir / old_rel
        old.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "samples/media" / new_rel, old)
        settings = ({"file": str(old)} if kind == "image_source" else
                    {"is_local_file": True, "local_file": str(old), "looping": True})
        client.call("CreateInput", sceneName=scene, inputName=name, inputKind=kind,
                    inputSettings=settings, sceneItemEnabled=True)
    client.call("CreateInput", sceneName=scene, inputName=NETWORK_NAME, inputKind="ffmpeg_source",
                inputSettings={"is_local_file": False, "input": NETWORK_URL, "close_when_inactive": True},
                sceneItemEnabled=False)
    # Switching collections tells OBS to save its own full scene structure, including UUIDs.
    client.call("SetCurrentSceneCollection", sceneCollectionName="Untitled")
    for _ in range(75):
        for path in scenes_dir.glob("*.json"):
            data = json.loads(path.read_text())
            if data.get("name") == "Rehome Studio" and all(
                    any(source["name"] == expected for source in data["sources"])
                    for expected in [NETWORK_NAME] + [s[0] for s in SOURCES]):
                output.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, output)
                return
        time.sleep(.2)
    raise RuntimeError("OBS failed to save expected sources")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--password", default="")
    p.add_argument("--old-directory", type=Path, required=True)
    p.add_argument("--scenes-directory", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    create(OBS(args.port, args.password), args.old_directory.resolve(), args.scenes_directory, args.output)
