"""Independent V0 probe of where sample 1 starts in the upstream fixture."""
from pathlib import Path
from struct import unpack_from
from hashlib import sha256

fixture = Path(__file__).resolve().parents[1] / "examples/openmpt-loader.mod"
raw = fixture.read_bytes()
length, _, _, loop_start, loop_length = unpack_from(">HBBHH", raw, 42)
order = list(raw[952:952 + raw[950]])
pcm_from_order = 1084 + (1 + max(order)) * 1024
pcm_from_eof = len(raw) - 2 * length  # this fixture contains just one sample
assert order == [0, 1, 2, 0]
assert pcm_from_order == pcm_from_eof == 4156
assert 2 * loop_length == 128 and loop_start == 0
print(f"orders={order}, sample1=[{pcm_from_order},{len(raw)}), loop=[4156,4284)")
print("loop_sha256=" + sha256(raw[4156:4284]).hexdigest())
