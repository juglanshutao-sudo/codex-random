import json
from pathlib import Path
from shaper import plan

base = json.loads(Path("examples/sleeve.json").read_text())
for end in (10, 16):
    for first, last in [(25,0),(0,25)]:
        try:
            plan(base | dict(end_width=end, first_plain=first, last_plain=last))
        except ValueError as exc:
            assert "reserved" in str(exc)
        else:
            raise AssertionError("oversize reserve accepted")
    result = plan(base | dict(end_width=end,tolerance=0,first_plain=16,last_plain=12))
    assert result["eligible"] == 0
    assert result["status"] == ("ready" if end==10 else "infeasible")
print("4 oversize reserves rejected; overlapping reserves covered all 24 rows in both taper cases")
