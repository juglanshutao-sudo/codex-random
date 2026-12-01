"""Isolate the BWF time word rollover; ask ffprobe to read two real files."""
import json
from pathlib import Path
import struct
import subprocess
import tempfile

source = Path(__file__).resolve().parents[1] / "examples/foley-reel.wav"
raw = source.read_bytes()
index = raw.index(b"bext") + 8 + 338
low, high = struct.unpack_from("<II", raw, index)
assert high == 0
cut = 96000
shifted = low + cut
with tempfile.TemporaryDirectory() as temp:
    candidate = Path(temp) / "shift.wav"
    candidate.write_bytes(raw[:index] + struct.pack("<Q", shifted) + raw[index + 8:])
    for path, expected in [(source, low), (candidate, shifted)]:
        data = subprocess.check_output(["ffprobe", "-v", "error", "-of", "json", "-show_entries",
                                        "format_tags=time_reference", str(path)])
        actual = int(json.loads(data)["format"]["tags"]["time_reference"])
        assert actual == expected
        print(path.name, "ffprobe=", actual, "high=", actual >> 32, "low=", actual % (1 << 32))
