"""Exercise normal HTTP retrieval and a third-party IIIF reader on a fresh build."""

from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
from urllib.request import urlopen

from iiif_prezi3 import Manifest
from PIL import Image


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    publish = Path(temp) / "published"
    handler = partial(Quiet, directory=str(publish))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        base = f"http://127.0.0.1:{server.server_port}"
        subprocess.run(
            [
                sys.executable,
                str(root / "folio.py"),
                "build",
                str(root / "example/inventory.json"),
                str(publish),
                "--base-url",
                base,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(base + "/manifest.json") as response:
                doc = Manifest.model_validate_json(response.read()).model_dump(
                    mode="json", by_alias=True, exclude_none=True
                )
            print("independent reader: iiif-prezi3", version("iiif-prezi3"))
            assert doc["type"] == "Manifest" and doc["label"]["zh-Hans"]
            for page in doc["items"]:
                ann = page["items"][0]["items"][0]
                text = page["annotations"][0]["items"][0]
                assert ann["target"] == text["target"] == page["id"]
                assert (
                    ann["motivation"] == "painting"
                    and text["motivation"] == "supplementing"
                )
                with urlopen(ann["body"]["id"]) as response:
                    content = response.read()
                    assert response.headers.get_content_type() == ann["body"]["format"]
                with Image.open(BytesIO(content)) as image:
                    image.load()
                    assert image.size == (page["width"], page["height"])
                print(
                    page["id"].split("/")[-1],
                    image.size,
                    hashlib.sha256(content).hexdigest()[:16],
                    text["body"]["value"].splitlines()[0],
                )
            assert [c["id"].split("/")[-1] for c in doc["items"]] == [
                "a-recto",
                "a-verso",
                "b-recto",
            ]
        finally:
            server.shutdown()
            thread.join()
