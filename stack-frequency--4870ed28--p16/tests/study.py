"""Measure empirical and modeled lengths alongside serialized frame fields."""
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rans import pack, parse, unpack
from run import cost

rng = random.Random(6416)
review_sample = bytes(rng.choices([0,1,126,254], weights=[9,5,3,1], k=587)) + bytes([255,2,255,2])

if __name__ == "__main__":
    print("sample p input_bits frame_bits header state table side CRC N_H0 I_model delta effective-minus-I")
    for name, raw, precisions in (
        ("review-6416", review_sample, (3,5,9,15)),
        ("shift.txt", (ROOT/"examples/shift.txt").read_bytes(), (7,9,12,15)),
        ("rans.py", (ROOT/"rans.py").read_bytes(), (8,12,15)),
    ):
        for p in precisions:
            encoded = pack(raw,p)
            decoded = unpack(encoded)
            assert decoded == raw
            info = cost(parse(encoded), decoded)
            wire = info["wire_bits"]
            print(name,p,info["original_bits"],info["frame_bits"],
                  wire["header_excluding_state"],wire["decoder_initial_state"],
                  wire["model"],wire["side"],wire["checksums"],
                  *(f"{info[k]:.6f}" for k in (
                      "empirical_zero_order_bits","model_ideal_bits","state_growth_bits",
                      "coder_minus_ideal_bits")))
