"""Wire format and input bounds shared by the producer and the verifier."""
import json
from pathlib import Path

DEFAULTS = {"new_rules": 16, "peaks": 2000, "steps": 10000,
            "query_steps": 1000, "rule_length": 64}
CEILINGS = {"new_rules": 64, "peaks": 20000, "steps": 50000,
            "query_steps": 10000, "rule_length": 128}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"JSON 含重复字段 {k}")
        result[k] = v
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def specification(raw):
    require(isinstance(raw, dict), "输入须为 JSON 对象")
    require(set(raw) <= {"alphabet", "equations", "words", "limits"}, "含未知输入字段")
    alphabet = raw.get("alphabet")
    require(isinstance(alphabet, list) and 1 <= len(alphabet) <= 32, "字母表须含 1–32 个字母")
    require(all(isinstance(c, str) and len(c) == 1 and c.isprintable() for c in alphabet)
            and len(set(alphabet)) == len(alphabet), "字母须为互异的单个可打印 Unicode 码点")
    symbols = set(alphabet)

    def word(w, limit):
        return isinstance(w, str) and len(w) <= limit and set(w) <= symbols

    eq = raw.get("equations")
    require(isinstance(eq, list) and len(eq) <= 64, "须提供至多 64 条等式")
    for i, pair in enumerate(eq, 1):
        require(isinstance(pair, list) and len(pair) == 2 and all(word(w, 64) for w in pair),
                f"等式 {i} 须为两个仅含表内符号且至多 64 码点的字符串")
    words = raw.get("words", [])
    require(isinstance(words, list) and len(words) <= 16 and all(word(w, 256) for w in words),
            "查询须为至多 16 个表内字符串，每个至多 256 码点")
    supplied = raw.get("limits", {})
    require(isinstance(supplied, dict) and supplied.keys() <= DEFAULTS.keys(), "预算字段无效")
    limits = {**DEFAULTS, **supplied}
    for k, v in limits.items():
        require(type(v) == int and 0 <= v <= CEILINGS[k], f"预算 {k} 须在 0–{CEILINGS[k]} 之间")
    return dict(alphabet=alphabet, equations=eq, words=words, limits=limits)
