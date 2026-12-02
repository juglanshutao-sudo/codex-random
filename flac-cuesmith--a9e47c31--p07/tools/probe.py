"""V0 feasibility check, independent of the eventual parser."""
import ctypes as C
from ctypes.util import find_library
import hashlib
from pathlib import Path
import struct
import subprocess
import json

demo = Path(__file__).resolve().parents[1] / "examples" / "two-pulses.flac"
data = demo.read_bytes()
assert data[:4] == b"fLaC"
info = int.from_bytes(data[18:26], "big")
rate, total = info >> 44, info & ((1 << 36) - 1)
second_track = 42 + 4 + 396 + 36 + 24
offset = struct.unpack_from(">Q", data, second_track)[0]
relative = struct.unpack_from(">Q", data, second_track + 36 + 12)[0]
print(f"STREAMINFO rate={rate}, frames/channel={total}; T02/I01 {offset} + {relative} = {offset+relative}")
assert (rate, total, offset + relative) == (44100, 176400, 99960)
lib = C.CDLL(find_library("FLAC"))
block = C.c_void_p()
lib.FLAC__metadata_get_cuesheet.argtypes = [C.c_char_p, C.POINTER(C.c_void_p)]
assert lib.FLAC__metadata_get_cuesheet(bytes(demo), C.byref(block))
lib.FLAC__metadata_object_cuesheet_is_legal.argtypes = [C.c_void_p, C.c_int, C.POINTER(C.c_char_p)]
reason = C.c_char_p()
try:
    assert lib.FLAC__metadata_object_cuesheet_is_legal(block, 1, C.byref(reason)), reason.value
finally:
    lib.FLAC__metadata_object_delete.argtypes = [C.c_void_p]
    lib.FLAC__metadata_object_delete(block)
print("libFLAC loaded native CUESHEET and accepted CD-DA subset")
metadata = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
    "-show_entries", "stream=codec_name,duration_ts,sample_rate,channels", "-of", "json", str(demo)])
print(json.loads(metadata)["streams"][0])
raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(demo),"-f","s16le","pipe:1"])
assert len(raw) == total * 4
assert hashlib.md5(raw).digest() == data[26:42]
print(f"Decoded PCM bytes={len(raw)}; STREAMINFO MD5 matches {hashlib.md5(raw).hexdigest()}")
