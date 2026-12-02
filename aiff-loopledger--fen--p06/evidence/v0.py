"""Independent decoder test for the unusual SSND offset and chunk order."""
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "samples"))
from make_demo import bell, MARKS

decoded = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(ROOT / "samples/bell.aiff"),
                                   "-f", "s16be", "-acodec", "pcm_s16be", "-"])
assert decoded == bell()
for start, end in ((4000, 12000), (14800, 22000)):
    print(f"frames [{start}, {end}) bytes {(end-start)*4} sha256 {hashlib.sha256(decoded[4*start:4*end]).hexdigest()}")
print(f"Independent FFmpeg decoder matched all {len(decoded)//4} original stereo frames.")
