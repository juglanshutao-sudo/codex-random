"""Compare generated RGB against independently decoded source and exported PNG."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from ham_lantern import Image, export_png


def ffmpeg(path, fmt):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
                                   "-frames:v", "1", "-threads", "1", "-f", "rawvideo", "-pix_fmt", fmt, "-"])


def compare(path):
    image = Image(path.read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "view.png"
        report = export_png(image, out)
        original = ffmpeg(path, "rgb24")
        rendered = ffmpeg(out, "rgb24")
        assert len(rendered) == image.width * image.height * 3
        assert original == rendered
        digest = sha256(rendered).hexdigest()
        assert report["rgb_sha256"] == digest
        print(f"{path.name}  {image.width}x{image.height}  {len(original)} RGB bytes  {digest}  identical")


if __name__ == "__main__":
    inputs = [Path(s) for s in sys.argv[1:]] or [root/"evidence"/"raw.iff",
              root/"evidence"/"byterun.iff", root/"examples"/"harbor.iff"]
    for source in inputs:
        compare(source)
