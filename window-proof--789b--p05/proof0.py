"""A hand-computed signed 12-bit / fractional-modality threshold witness."""
import hashlib
import json
from pathlib import Path
import numpy as np
from pipeline import unpack, window, quantize

words = np.array([0xA800, 0xAFFF, 0xA000, 0xA001, 0xA7FF], dtype=np.uint16)
stored = unpack(words, 12, True)
modality = stored * 0.5 - 0.5
pixels = quantize(window(modality, 0, 1, "LINEAR"), True)
assert stored.tolist() == [-2048, -1, 0, 1, 2047]
assert modality.tolist() == [-1024.5, -1, -0.5, 0, 1023]
assert pixels.tolist() == [255, 255, 255, 0, 0]
print(json.dumps(dict(kernel_sha256=hashlib.sha256(Path(__file__).with_name("pipeline.py").read_bytes()).hexdigest(),
                      words=words.tolist(), stored=stored.tolist(), modality=modality.tolist(),
                      monochrome1_threshold_pixels=pixels.tolist()), indent=2))
