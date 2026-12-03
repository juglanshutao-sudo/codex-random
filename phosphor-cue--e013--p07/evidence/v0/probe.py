"""Four-command graphical-track probe, independent of the final decoder."""
import hashlib
import json
from pathlib import Path
import subprocess

here = Path(__file__).resolve().parent
def packet(op, data):
    return bytes([9, op, 0, 0, *data]).ljust(24, b'\0')

# Entry 1 red (0xf00), entry 2 green (0x0f0), entry 3 blue (0x00f).
raw = b''.join([
    packet(30, [0, 0, 60, 0, 3, 48, 0, 15] + [0]*8),
    packet(1, [1, 0]),
    packet(6, [1, 2, 1, 1] + [32]*12),
    packet(38, [0, 1, 1, 1] + [32]*12),
])
(here/'probe.cdg').write_bytes(raw)
cmd = ['ffmpeg', '-v', 'error', '-f', 'cdg', '-i', str(here/'probe.cdg'),
       '-vf', 'select=eq(n\\,3)', '-fps_mode', 'passthrough', '-frames:v', '1',
       '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
pixels = subprocess.check_output(cmd)
known = bytearray(bytes([255, 0, 0])*(300*216))
for y in range(12, 24):
    p = 3*(300*y + 6)
    known[p:p+3] = bytes([0, 0, 255])
assert pixels == known
print(json.dumps({'packets': len(raw)//24, 'size': [300,216],
                  'pixel_6_12': list(pixels[10818:10821]),
                  'all_rgb_bytes_agree': True, 'ffmpeg_rgb_sha256': hashlib.sha256(pixels).hexdigest(),
                  'ffmpeg_version':subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]}, indent=2))
