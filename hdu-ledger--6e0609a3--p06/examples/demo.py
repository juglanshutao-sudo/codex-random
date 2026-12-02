"""Compare a clean observation with reproducible transport faults."""
import io
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hdu_ledger import audit, table

raw = (ROOT / "examples/night.fits").read_bytes()


def flip(data, offset):
    return data[:offset] + bytes([data[offset] ^ 1]) + data[offset + 1:]


for label, sample in [
    ("clean", raw),
    ("primary OBJECT byte changed @ 411", flip(raw, 411)),
    ("binary-table data changed @ 11535", flip(raw, 11535)),
    ("ASCII-table padding changed @ 20159", flip(raw, 20159)),
    ("EOF in last data block @ 20159", raw[:-1]),
]:
    print(f"\n{label}")
    print(table(audit(io.BytesIO(sample))))
