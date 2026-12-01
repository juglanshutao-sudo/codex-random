# P05 independent CLI and format review

Reviewer /root/p12, 2026-12-01 UTC. Fresh read-only export of project commit 515fdc0af6f3ed919cc02c9011fef272585cbf94. Python 3.12.14. Commands below run from the exported project in temporary storage.

`python -B -m unittest discover -v` passed all five tests, including FFmpeg pixel comparison in both poster modes. The zero-duration step produced FFmpeg non-monotone DTS warnings. `python -B reliquary.py samples/lantern-shoal.apng /tmp/lantern` followed by `diff -qr evidence/lantern-shoal /tmp/lantern` matched every frame and the manifest, with seven frames and 97/60 s. I separately synthesized two grayscale pixels (black/white) at each of 1, 2, 4 and 8 bits, made each end of the range transparent in turn, and read the exported alpha planes. All eight matched the manually expected 00ff or ff00.

**High — unchecked metadata can publish unreadable output.** Starting with samples/operations.apng, after byte 33 insert a CRC-correct gAMA with a single data byte 01. V1 reports success and publishes all four stills and a manifest. Reopening the first output with Pillow raises ValueError, “Truncated gAMA chunk”. The script validates image data in an isolated PNG containing only PLTE/tRNS, then copies unchecked color fields directly into every still. Validate retained metadata against its chunk requirements before publishing. A test should exercise an invalid field and reopen a valid metadata-bearing export. The [PNG gAMA specification](https://www.w3.org/TR/png-3/#11gAMA) requires a four-byte gamma.

Reproducing input from the project directory:

```python
import struct, zlib
from pathlib import Path
source = Path("samples/operations.apng").read_bytes()
kind_data = b"gAMA\x01"
chunk = struct.pack(">I", 1) + kind_data + struct.pack(">I", zlib.crc32(kind_data))
Path("/tmp/bad-gamma.apng").write_bytes(source[:33] + chunk + source[33:])
```

`python reliquary.py /tmp/bad-gamma.apng /tmp/new-gamma-stills` returned 0. `Image.open("/tmp/new-gamma-stills/frame-00001.png").load()` failed. Re-run that reproduction and the original fresh-directory export on the fix.
