"""输入契约与原子写文件。此模块不包含数论求解逻辑。"""
import json
import math
import os
from contextlib import contextmanager
from pathlib import Path
import tempfile


FORMAT = "lift-orchard/1"
COVER_FORMAT = "lift-orchard/cover-1"


def checked_problem(spec):
    if type(spec) is not dict or set(spec) != {"coefficients", "prime", "exponent"}:
        raise ValueError("输入必须包含且仅包含 coefficients、prime、exponent")
    p, e, coeff = spec["prime"], spec["exponent"], spec["coefficients"]
    if type(p) is not int or not 2 <= p <= 251 or any(p % d == 0 for d in range(2, math.isqrt(p)+1)):
        raise ValueError("prime 必须是 2 至 251 的素数")
    if type(e) is not int or not 1 <= e <= 128:
        raise ValueError("exponent 必须是 1 至 128 的整数")
    if type(coeff) is not list or not 1 <= len(coeff) <= 129:
        raise ValueError("coefficients 需要 1 至 129 个整数，从常数项开始")
    if any(type(a) is not int or a.bit_length() > 2048 for a in coeff):
        raise ValueError("每个系数须为不超过 2048 位的整数")
    return {"coefficients": coeff.copy(), "prime": p, "exponent": e}


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"重复 JSON 键 {key}")
            result[key] = value
        return result
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle, object_pairs_hook=unique)


@contextmanager
def atomic_text(path):
    path = Path(path)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=path.parent,
                                     prefix=f".{path.name}.", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            yield handle
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
