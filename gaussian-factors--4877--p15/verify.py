"""Standalone certificate checker. Requires only Python's standard library."""
import argparse
import json
import sys
from math import isqrt
from pathlib import Path

MAX_NORM = 10**12
MAX_BYTES = 65536


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(x, lo, hi):
    require(type(x) is int and lo <= x <= hi, f"整数必须在 [{lo}, {hi}] 内。")
    return x


def point(z, limit):
    require(type(z) is list and len(z) == 2, "格点必须是两个整数组成的数组。")
    return tuple(integer(x, -limit, limit) for x in z)


def keys(obj, expected):
    require(type(obj) is dict and set(obj) == set(expected.split()), "证书字段缺失或多余。")


def sequence(array, maximum):
    require(type(array) is list and len(array) <= maximum, "数组类型或长度无效。")
    return array


def length2(z):
    return z[0]*z[0] + z[1]*z[1]


def multiply(z, w):
    return (z[0]*w[0] - z[1]*w[1], z[0]*w[1] + z[1]*w[0])


def prime_integer(p):
    if p == 2:
        return True
    return p > 2 and p % 2 == 1 and all(p % d for d in range(3, isqrt(p)+1, 2))


def check_split(row, p):
    t = integer(row["sqrt_minus_one"], 0, p-1)
    require((t*t + 1) % p == 0, "模平方根无效。")
    a, b = (p, 0), (t, 1)
    for q in sequence(row["euclid_quotients"], 100):
        require(b != (0, 0), "欧几里得链在零后继续。")
        product = multiply(point(q, p), b)
        r = a[0]-product[0], a[1]-product[1]
        require(length2(r) < length2(b), "欧几里得余数范数未下降。")
        a, b = b, r
    require(b == (0, 0) and length2(a) == p, "欧几里得链没有给出范数 p 的最大公因子。")
    x, y = sorted(map(abs, a))
    return {(x, y), (y, x)}


def verify(doc, expect=None):
    keys(doc, "format input norm rational unit factors")
    require(doc["format"] == "gaussian-factor/1", "证书格式版本未知。")
    z = point(doc["input"], isqrt(MAX_NORM))
    n = integer(doc["norm"], 1, MAX_NORM)
    require(length2(z) == n, "输入与范数不符。")
    require(expect is None or tuple(expect) == z, "证书输入与指定格点不符。")
    rational_product = 1
    previous = 1
    allowed = set()
    for row in sequence(doc["rational"], 40):
        require(type(row) is dict, "有理素数记录无效。")
        p = integer(row.get("p"), 2, n)
        split = p % 4 == 1
        fields = "p exponent sqrt_minus_one euclid_quotients" if split else "p exponent"
        keys(row, fields)
        e = integer(row["exponent"], 1, n.bit_length())
        require(p > previous and prime_integer(p), "有理素数未递增或并非素数。")
        previous = p
        rational_product *= p**e
        require(rational_product <= n, "有理素数幂乘积超过范数。")
        if split:
            allowed.update(check_split(row, p))
        else:
            allowed.add((1, 1) if p == 2 else (p, 0))
    require(rational_product == n, "有理素数幂乘积不等于范数。")
    unit = point(doc["unit"], 1)
    require(length2(unit) == 1, "单位无效。")
    product, current, norm_product = unit, z, 1
    order = (0, 0, 0)
    for row in sequence(doc["factors"], 40):
        keys(row, "prime exponent quotients")
        g = point(row["prime"], isqrt(n))
        key = (length2(g), *g)
        require(g in allowed and key > order, "高斯因子非规范、非素或次序不符。")
        order = key
        e = integer(row["exponent"], 1, n.bit_length())
        chain = sequence(row["quotients"], n.bit_length())
        require(len(chain) == e, "整除链长度与指数不符。")
        for pair in chain:
            q = point(pair, isqrt(n))
            require(multiply(q, g) == current, "整除链的乘法等式不成立。")
            current = q
            product = multiply(product, g)
            norm_product *= key[0]
    require(current == unit and product == z and norm_product == n, "单位、乘回或范数核验失败。")
    return z


def unique_dict(pairs):
    obj = {}
    for name, value in pairs:
        require(name not in obj, "证书含重复字段。")
        obj[name] = value
    return obj


def load_certificate(filename):
    if filename == "-":
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    else:
        with Path(filename).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "证书超过 64 KiB。")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_dict)
    except RecursionError as exc:
        raise ValueError("证书嵌套过深。") from exc


def report(filename, expect):
    a, b = verify(load_certificate(filename), expect)
    print(f"核验通过  格点 ({a}, {b})  范数 {a*a+b*b}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="独立核验高斯整数分解证书")
    parser.add_argument("file", help="JSON 路径或 -（标准输入）")
    parser.add_argument("--expect", type=int, nargs=2, metavar=("A", "B"))
    args = parser.parse_args()
    try:
        report(args.file, args.expect)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"核验失败  {exc}\n")
