"""V0 scalar probe of fixed range and all 256 code centres."""
import hashlib
import json
import math
from pathlib import Path


def probe():
    rows = {}
    for mu in (0, 255):
        def reconstruct(code):
            u = (2 * code - 255) / 255
            if not mu or abs(u) == 1:
                return u
            return math.copysign(math.expm1(abs(u) * math.log1p(mu)) / mu, u)

        def encode(sample):
            sample = max(-1., min(1., sample))
            u = math.copysign(math.log1p(mu * abs(sample)) / math.log1p(mu), sample) if mu else sample
            return 128 + math.floor(127.5 * u)

        decoded = [reconstruct(i) for i in range(256)]
        trials = []
        for db in (-60, 0, 3):
            xs = [10**(db / 20) * math.sin(math.tau*i/4096) for i in range(4096)]
            error = sum((x - reconstruct(encode(x)))**2 for x in xs)
            trials.append({"peak_dbfs": db, "sqnr_db": 10*math.log10(sum(x*x for x in xs)/error)})
        rows[str(mu)] = {
            "code_centre_roundtrips": sum(encode(x) == i for i, x in enumerate(decoded)),
            "zero_reconstruction": reconstruct(encode(0)),
            "largest_step": max(b-a for a, b in zip(decoded, decoded[1:])),
            "smallest_step": min(b-a for a, b in zip(decoded, decoded[1:])),
            "trials": trials,
        }
    assert all(r["code_centre_roundtrips"] == 256 for r in rows.values())
    return {"spike_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "results": rows}


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
