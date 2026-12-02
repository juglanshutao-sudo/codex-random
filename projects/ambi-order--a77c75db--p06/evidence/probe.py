"""V0 independent Decimal vectors and a separate external FFmpeg matrix probe."""
from decimal import Decimal, localcontext
import json
import struct
import subprocess

probes = [(0, 101, 0, 0), (0, 0, -202, 0), (0, 0, 0, 303),
          (1000, 31, -57, 119), (-2000, -13, 17, -19), (23169, 0, 0, 0)]
with localcontext() as ctx:
    ctx.prec = 70
    boost = Decimal(2).sqrt()
    expected = [(round(w * boost), y, z, x) for w, x, y, z in probes]
raw = b"".join(struct.pack("<4h", *row) for row in probes)
output = subprocess.run(["ffmpeg", "-loglevel", "error", "-nostdin", "-f", "s16le",
    "-ar", "48000", "-ac", "4", "-i", "pipe:0", "-af",
    "aformat=sample_fmts=dbl,pan=4c|c0=1.4142135623730951*c0|c1=c2|c2=c3|c3=c1",
    "-f", "s16le", "pipe:1"], input=raw, capture_output=True, check=True).stdout
observed = list(struct.iter_unpack("<4h", output))
print(json.dumps({"input_fuma": probes, "decimal_70_expected_ambix": expected,
                  "ffmpeg_ambix": observed, "matches": expected == observed}, indent=2))
assert expected == observed
