"""V0 control: derive the second SHP header independently of the SHX."""
import json
from pathlib import Path
import struct

base = Path(__file__).resolve().parents[1] / "data/ne_110m_geographic_lines"
shp = base.with_suffix(".shp").read_bytes()
shx = bytearray(base.with_suffix(".shx").read_bytes())
first_len = struct.unpack_from(">i", shp, 104)[0]
expected = 100 + 8 + 2 * first_len
before = struct.unpack_from(">i", shx, 108)[0] * 2
struct.pack_into(">i", shx, 108, before // 2 + 1)
after = struct.unpack_from(">i", shx, 108)[0] * 2
assert expected == before and after == expected + 2
print(json.dumps({"shx_field_byte": 108, "record": 2, "expected_byte": expected,
                  "clean_index_byte": before, "changed_index_byte": after}, indent=2))
