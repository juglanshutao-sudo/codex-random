"""Stand-alone proof verification. It does not use solver.py or search the graph."""
from itertools import combinations

from formats import SCHEMA, identity


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(table, proof):
    require(isinstance(proof, dict), "证书必须是对象")
    require(proof.get("format") == SCHEMA, "证书版本不匹配")
    require(proof.get("table_sha256") == identity(table), "码表标识与证书不符")
    words = list(table.values())
    keys = {"format", "table_sha256", "verdict"}
    verdict = proof.get("verdict")
    if verdict == "unique":
        require(set(proof) == keys | {"closed_residuals"}, "闭包证书字段不符")
        values = proof["closed_residuals"]
        require(isinstance(values, list) and all(isinstance(v, str) for v in values),
                "余串列表无效")
        states = set(values)
        require(len(states) == len(values) and "" not in states, "余串重复或含空串")
        require("" not in words, "空码字导致歧义")

        def transition(start, end, cost):
            require(end in states, f"闭包遗漏转移到 {end!r}")

    elif verdict == "ambiguous":
        require(set(proof) == keys | {"stream", "parses", "lower_than_witness"},
                "反例证书字段不符")
        stream = proof["stream"]
        parses = proof["parses"]
        require(isinstance(stream, str) and isinstance(parses, list) and len(parses) == 2,
                "缺少两列分段或公共编码串")
        for sequence in parses:
            require(isinstance(sequence, list)
                    and all(isinstance(n, str) and n in table for n in sequence),
                    "分段含无效源符号")
            require("".join(table[n] for n in sequence) == stream, "分段与编码串不相等")
        require(parses[0] != parses[1], "两条源消息必须不同")
        length = len(stream)
        labels = proof["lower_than_witness"]
        require(isinstance(labels, dict)
                and all(isinstance(r, str) and r and type(v) is int and 0 <= v < length
                        for r, v in labels.items()), "下界标签无效")
        require(length == 0 or "" not in words, "空码字已有更短见证")
        states = set(labels)

        def transition(start, end, cost):
            start_value = 0 if start is None else labels[start]
            require(labels.get(end, length) <= start_value + cost,
                    f"最短长度下界在 {start!r} → {end!r} 处失效")
    else:
        raise ValueError("未知结论")

    for state in states:
        require(any(len(w) > len(state) and w.endswith(state) for w in words),
                "含有并非真后缀的状态")
    # Independently recreate seeds and all outgoing edges that constrain the proof.
    for x, y in combinations(words, 2):
        common = min(len(x), len(y))
        if x[:common] == y[:common]:
            transition(None, x[common:] or y[common:], max(len(x), len(y)))
    for state in sorted(states):
        for word in words:
            matched = min(len(word), len(state))
            if word[:matched] == state[:matched]:
                following = state[matched:] or word[matched:]
                transition(state, following, max(0, len(word) - len(state)))
    return verdict
