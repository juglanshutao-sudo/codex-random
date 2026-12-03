"""Emit a reproducible comparison to the independent full-subsequence baseline."""
import json
import platform
from test_stage import Oracle, sample, read
from stage import Stage

cases = []
for key, obj in [("night-watch",read("night-watch")), *[(n, sample(n)) for n in range(32)]]:
    stage, oracle = Stage(obj), Oracle(obj)
    best = oracle.min_cues()
    result = stage.shortest(10000)
    expected = None if best is None else list(best[0])
    assert result.get("lines") == expected
    if best is not None:
        assert set(result["worlds"]) == best[1]
    cases.append(dict(case=key, brute_force_subsequences=2**len(stage.lines),
                      oracle_minimum=expected, solver=result))
print(json.dumps(dict(python=platform.python_version(), cases=cases), ensure_ascii=False, indent=2))
