"""Independent-segment declaration must survive full offline reconstruction."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from range_reel import extract, parse

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "plain.ts").write_bytes(b"fixture")
    text = "#EXTM3U\n#EXT-X-TARGETDURATION:1\n#EXT-X-INDEPENDENT-SEGMENTS\n#EXTINF:1,\nplain.ts\n#EXT-X-ENDLIST\n"
    extract(parse(text), root, root / "out")
    declared = "#EXT-X-INDEPENDENT-SEGMENTS" in (root / "out/index.m3u8").read_text().splitlines()
    print(f"INDEPENDENT-SEGMENTS in input: True; in output: {declared}")
    sys.exit(0 if declared else 1)
