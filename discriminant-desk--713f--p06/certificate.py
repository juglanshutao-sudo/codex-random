"""Standalone checker. Uses polynomial evaluations, independent of the reducer."""


import json


def load_certificate(source):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"JSON 对象含重复键 {key!r}")
            result[key] = value
        return result

    def invalid_constant(token):
        raise ValueError(f"JSON 数值常量无效：{token}")

    return json.load(source, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def _int_vector(obj, length):
    return isinstance(obj, list) and len(obj) == length and all(type(i) is int for i in obj)


def verify(doc):
    if not isinstance(doc, dict) or doc.get("format") != "discriminant-desk/1":
        raise ValueError("证书格式或版本无法识别")
    original, reduced, m = (doc.get(key) for key in ("original", "reduced", "matrix"))
    if not _int_vector(original, 3) or not _int_vector(reduced, 3):
        raise ValueError("original 和 reduced 须各含三个整数")
    if not isinstance(m, list) or len(m) != 2 or not all(_int_vector(row, 2) for row in m):
        raise ValueError("matrix 须为 2×2 整数矩阵")
    (p, q), (r, s) = m
    if p*s - q*r != 1:
        raise ValueError("矩阵行列式须为 +1")
    a, b, c = original
    d = b*b - 4*a*c
    if a <= 0 or d >= 0 or type(doc.get("discriminant")) is not int or doc["discriminant"] != d:
        raise ValueError("原型正定性或判别式不成立")
    A, B, C = reduced
    if not (0 < A <= C and -A < B <= A and (A != C or B >= 0)):
        raise ValueError("结果未满足约化边界")

    def value(x, y):
        return a*x*x + b*x*y + c*y*y

    # A homogeneous quadratic is uniquely determined by these three evaluations.
    if (value(p,r), value(q,s), value(p+q,r+s)) != (A, C, A+B+C):
        raise ValueError("矩阵代换结果与约化型不符")
