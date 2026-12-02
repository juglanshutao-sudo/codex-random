"""Independent feasibility probe using Pillow and the published OME example pair."""
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
from PIL import __version__

base = Path(__file__).resolve().parents[1] / "examples" / "official"
print("Pillow", __version__)
identities = {}
for path in sorted(base.glob("*.tif")):
    with Image.open(path) as img:
        root = ET.fromstring(img.tag_v2[270])
        identities[root.get("UUID")] = (path.name, img.n_frames)
        print(path.name, img.size, img.n_frames, root.get("UUID"))
for tag in root.findall(".//{*}TiffData"):
    uid = tag.find("{*}UUID")
    name, nframes = identities[uid.text]
    ifd = int(tag.get("IFD"))
    assert name == uid.get("FileName") and ifd < nframes
    print("Z T C -> file IFD", tag.get("FirstZ"), tag.get("FirstT"), tag.get("FirstC"), name, ifd)
assert len(identities) == 2
