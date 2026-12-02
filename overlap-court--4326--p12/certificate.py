"""Finite confluence certificates. Verification uses no successor search."""
import hashlib
import json

FORMAT = "overlap-court-proof/1"


def rules_digest(rules):
    data = sorted((r.name, r.lhs, r.rhs) for r in rules)
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def make_proof(rules, report):
    claim = report["status"]
    if claim == "unknown":
        return None
    if claim == "nonconfluent":
        chosen = [next(p for p in report["peaks"] if p["status"] == "separated")]
    else:
        chosen = report["peaks"]
    return {"format": FORMAT, "rules_sha256": rules_digest(rules), "claim": claim,
            "diagrams": [{"source": p["source"], "paths": p["paths"]} for p in chosen]}


def critical_sites(rules):
    """Anchor the first occurrence at 0; place every second start to its right."""
    required = set()
    for a in rules:
        for b in rules:
            for pos in range(len(a.lhs)):
                if pos == 0 and a.name == b.name:
                    continue
                shared = min(len(a.lhs) - pos, len(b.lhs))
                if a.lhs[pos:pos + shared] == b.lhs[:shared]:
                    source = a.lhs + b.lhs[shared:]
                    required.add((source, tuple(sorted(((a.name, 0), (b.name, pos))))))
    return required


def replay(source, path, by_name):
    if not isinstance(path, list) or not path:
        raise ValueError("每条分支须包含至少一步")
    word = source
    for i, move in enumerate(path, 1):
        if not isinstance(move, dict) or set(move) != {"rule", "at", "to"}:
            raise ValueError(f"第 {i} 步字段错误")
        name, at = move["rule"], move["at"]
        if not isinstance(name, str) or name not in by_name or type(at) is not int:
            raise ValueError(f"第 {i} 步的规则或位置无效")
        rule = by_name[name]
        if at < 0 or not word.startswith(rule.lhs, at):
            raise ValueError(f"第 {i} 步的左部在指定位置不匹配")
        word = word[:at] + rule.rhs + word[at + len(rule.lhs):]
        if word != move["to"]:
            raise ValueError(f"第 {i} 步的落点与规则不符")
    return word


def verify(rules, proof):
    if not isinstance(proof, dict) or set(proof) != {"format", "rules_sha256", "claim", "diagrams"}:
        raise ValueError("证书须包含格式、规则指纹、结论与分叉证明")
    if proof["format"] != FORMAT or proof["rules_sha256"] != rules_digest(rules):
        raise ValueError("证书格式或规则指纹不匹配")
    claim, rows = proof["claim"], proof["diagrams"]
    if claim not in ("confluent", "nonconfluent") or not isinstance(rows, list):
        raise ValueError("证书须给出确定的合流或不合流结论")
    if claim == "nonconfluent" and len(rows) != 1:
        raise ValueError("不合流证书须给出一对分离的正规形")
    by_name = {r.name: r for r in rules}
    required = critical_sites(rules) if claim == "confluent" else set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"source", "paths"}:
            raise ValueError(f"第 {i} 个分叉的字段错误")
        source, paths = row["source"], row["paths"]
        if not isinstance(source, str) or not isinstance(paths, list) or len(paths) != 2:
            raise ValueError(f"第 {i} 个分叉须有一个起点与两条路径")
        source.encode("utf-8")
        ends = [replay(source, path, by_name) for path in paths]
        if claim == "confluent":
            key = (source, tuple(sorted((p[0]["rule"], p[0]["at"]) for p in paths)))
            if key not in required or ends[0] != ends[1]:
                raise ValueError(f"第 {i} 个分叉重复、非临界或终点未汇合")
            required.remove(key)
        elif ends[0] == ends[1] or any(r.lhs in w for w in ends for r in rules):
            raise ValueError("不合流证据须抵达两个不同的不可约词")
    if required:
        raise ValueError(f"证书遗漏 {len(required)} 个临界分叉")
    return {"verified": True, "claim": claim, "diagrams": len(rows)}
