"""Build a transition whose continuous true peak exceeds both solo peaks."""
import json
import math
from pathlib import Path
import struct
import tempfile
import wave

from verify import album


def run(root):
    tracks = []
    for part in range(3):
        file = root / f"part-{part}.wav"
        rate = 48000
        raw = [0.02 * math.sin(i * math.tau * 500 / rate) for i in range(rate)]
        if part == 1:
            raw[-256:] = [-0.65*i/64 for i in range(64)] + [-0.65]*192
        if part == 2:
            raw[:256] = [0.65]*192 + [0.65*i/64 for i in reversed(range(64))]
        with wave.open(str(file), "wb") as stream:
            stream.setparams((1, 2, rate, 0, "NONE", ""))
            stream.writeframes(b"".join(struct.pack("<h", round(v * 32767)) for v in raw))
        tracks.append(file)
    result = album(tracks, root/"release", "--target", -14, "--ceiling", -2)
    proof = result["gain_decision"]
    assert result["status"] == "peak_limited"
    assert proof["input_peak_witness"] == {
        "continuous_album": True, "standalone_track_ids": [],
        "adjacent_pairs_matching_dbtp": [[2, 3]]}
    solo = max(track["before"]["dbtp"] for track in result["tracks"])
    assert result["before"]["dbtp"] - solo > .5
    assert proof["gain_shortfall_db"] > 0
    assert abs(proof["peak_budget_db"] - result["shared_gain_db"]) < 1e-7
    assert result["worst_output_dbtp"] <= -2
    print(json.dumps({"solo_max_dbtp": solo, "continuous_dbtp": result["before"]["dbtp"],
                      "rendered_dbtp": result["worst_output_dbtp"], **proof}, indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        run(Path(temp))
