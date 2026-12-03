"""Small buffered baseline with a handwritten golden packet."""
import json

wire = bytes.fromhex("01034b00ff")
runs = []
for mask in range(1 << (len(wire) - 1)):
    cuts = [0] + [i for i in range(1, len(wire)) if mask & (1 << (i - 1))] + [len(wire)]
    saved = bytearray()
    complete = []
    for left, right in zip(cuts, cuts[1:]):
        saved.extend(wire[left:right])
        if len(saved) >= 2 and len(saved) == 2 + saved[1]:
            complete.append([saved[0], bytes(saved[2:]).hex()])
    assert complete == [[1, "4b00ff"]]
    payload = bytes.fromhex(complete[0][1])
    assert bytes([1, len(payload)]) + payload == wire
    runs.append(cuts)
assert wire[:-1] + b'\x00' != wire
print(json.dumps({"wire": wire.hex(), "completed_at": len(wire), "cut_positions": runs,
                  "lossy_rewrite": (wire[:-1] + b'\x00').hex()}, indent=2))
