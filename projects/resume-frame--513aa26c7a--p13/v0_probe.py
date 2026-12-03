"""The two hand-computed witnesses used to freeze the first runnable evaluator."""
import json
from pathlib import Path
from machine import Machine

here = Path(__file__).parent
for name, expected in (("two-asks", 8), ("forward", 107)):
    program = json.loads((here / "examples" / (name + ".json")).read_text())
    result = Machine().run(program)
    assert result.get("value") == expected, result
    print(json.dumps({"example": name, **result}, separators=(",", ":")))
