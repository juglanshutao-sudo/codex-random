"""Replay a single free-generator witness by backward substitution."""
import json
from action import BudgetExceeded


SCHEMA = "artin-witness-v1"


def read_certificate(path):
    def unique_keys(pairs):
        doc = {}
        for key, value in pairs:
            if key in doc:
                raise ValueError(f"证书字段重复 {key}")
            doc[key] = value
        return doc
    with path.open(encoding="utf-8") as src:
        return json.load(src, object_pairs_hook=unique_keys)


def single_image(word, g, limit):
    # phi_(uv) = phi_u o phi_v, so substitute crossings from the right.
    current = [g]
    for step, crossing in enumerate(reversed(word), 1):
        i = abs(crossing)
        if crossing > 0:
            substitutions = {i: (i, i+1, -i), i+1: (i,)}
        else:
            substitutions = {i: (i+1,), i+1: (-i-1, i, i+1)}
        reduced = []
        for x in current:
            source = substitutions.get(abs(x), (abs(x),))
            letters = source if x > 0 else (-s for s in reversed(source))
            for s in letters:
                if reduced and reduced[-1] == -s:
                    reduced.pop()
                else:
                    reduced.append(s)
        if len(reduced) > limit:
            raise BudgetExceeded(f"反向重放第 {step} 步需 {len(reduced)} 个字母，上限 {limit}")
        current = reduced
    return current


def verify(doc, limit):
    fields = {"schema", "strands", "left", "right", "generator", "left_image", "right_image"}
    if type(doc) is not dict or set(doc) != fields or doc["schema"] != SCHEMA:
        raise ValueError("证书结构或版本不符")
    n, g = doc["strands"], doc["generator"]
    if type(n) is not int or not 2 <= n <= 256 or type(g) is not int or not 1 <= g <= n:
        raise ValueError("证书股数或生成元越界")
    if type(limit) is not int or limit < 1:
        raise ValueError("验证上限须为正整数")
    for key, bound in (("left", n-1), ("right", n-1), ("left_image", n), ("right_image", n)):
        values = doc[key]
        if type(values) is not list or any(type(i) is not int or not 1 <= abs(i) <= bound for i in values):
            raise ValueError(f"证书字段 {key} 不是合法的有符号字")
    if doc["left_image"] == doc["right_image"]:
        raise ValueError("两份声明的映像相同")
    for side in ("left", "right"):
        if single_image(doc[side], g, limit) != doc[side + "_image"]:
            raise ValueError(f"证书字段 {side}_image 与原始交叉词重放结果不符")
