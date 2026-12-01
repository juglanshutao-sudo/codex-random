"""Check exported classroom files, including PCM decoding and scan oracles."""
import csv
import json
from pathlib import Path
import sys
import wave

import numpy as np
from PIL import Image

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidence/classroom")
rows = {r["id"]: r for r in json.loads((out / "results.json").read_text())}
expected = {"board-8k": [37], "board-16k": [37], "line-chord": [-60, 60],
            "line-whistle": [-120, -60, 60, 120], "compact-8k": [37], "zero-aperture": []}
assert set(rows) == set(expected)
for name, expected_peaks in expected.items():
    r = rows[name]
    assert r["candidates_deg"] == expected_peaks, name
    assert r["max_relative_curve_error"] < 1e-11, name
    if expected_peaks:
        assert r["nearest_candidate_error_deg"] == 0.
    else:
        assert r["status"] == "flat" and r["estimate_deg"] is None
    directory = out / name
    p = np.load(directory / "pressure.npy", allow_pickle=False)
    with wave.open(str(directory / "microphones.wav")) as wav:
        assert (wav.getnchannels(), wav.getnframes(), wav.getframerate()) == (*p.shape, r["fs_hz"])
        pcm = np.frombuffer(wav.readframes(p.shape[1]), dtype="<i2").reshape(p.T.shape)
    np.testing.assert_allclose(p.T * r["pcm_counts_per_pressure"], pcm, rtol=0, atol=.500001)
    image = Image.open(directory / "response.png")
    image.load()
    assert image.width > 1000 and np.std(image.convert("RGB")) > 15
    with (directory / "scan.csv").open() as stream:
        data = list(csv.DictReader(stream))
    assert [float(x["angle_deg"]) for x in data] == list(range(-180, 180))
    np.testing.assert_allclose([float(x["fractional_power"]) for x in data],
                               [float(x["pairwise_oracle"]) for x in data], atol=2e-13)
    print(name, "PASS", len(data), "angles,", *p.shape, "mic × frames")
np.testing.assert_allclose(rows["board-8k"]["span_samples"] * 2, rows["board-16k"]["span_samples"])
assert rows["board-8k"]["half_power_total_deg"] < rows["compact-8k"]["half_power_total_deg"]
assert rows["line-whistle"]["estimate_error_deg"] == 180.
print("PASS: sample-rate scaling, aperture change and ambiguous first-choice error")
