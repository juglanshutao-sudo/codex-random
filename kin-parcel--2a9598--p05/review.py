"""Private, reproducible explanations of the source-to-parcel projection."""
from collections import Counter
import hashlib
import json

from gedkin import ParcelError, model, parse, render, verify, walk


REASONS = {
    "included": "此人员或成员关系出现在分享件",
    "explicit_private": "操作者显式排除此人",
    "restricted_person": "源人物记录有 RESN",
    "restricted_family": "源家庭记录有 RESN",
    "restricted_link": "成员指针至少一端有 RESN",
    "uncertain_link": "源亲子主张为 CHALLENGED 或 DISPROVEN",
    "generation_limit": "仍有公开方向路径，但最短路径超过代数上限",
    "privacy_barrier": "若放开人物及家庭隐私可沿有效方向关系到达，当前无公开路径",
    "no_directional_path": "沿指定方向的有效成员关系无法从种子到达",
    "family_not_traversed": "此人已选，但该家庭没有在限定代数内走过公开的亲子步",
}


def field_counts(roots):
    counts = Counter()
    stack = [(r, r.tag, 1) for r in roots]
    while stack:
        node, path, depth = stack.pop()
        counts[path] += 1
        for child in node.children:
            # Keep unusual extension nesting from growing the report quadratically.
            if depth < 8:
                subpath = f"{path}.{child.tag}"
            elif depth == 8:
                subpath = path + ".*"
            else:
                subpath = path
            stack.append((child, subpath, depth + 1))
    return counts


def explain(roots, tree, public, ledger):
    """Compute reasons with two bounded linear graph walks, without copying raw facts."""
    explicit = set(ledger["explicit_private"])
    ids = {row["original"]: row["shared"] for row in ledger["included"]}
    fids = ledger["family_map"]
    # A shortest path to any reachable person uses fewer hops than the number of people.
    params = (tree, ledger["seed"], ledger["direction"], len(tree.people))
    unrestricted, _ = walk(*params, set(), set())
    reachable, _ = walk(*params, explicit | tree.restricted_people, tree.restricted_families)

    def person_reason(person):
        if person in ids:
            return "included"
        if person in explicit:
            return "explicit_private"
        if person in tree.restricted_people:
            return "restricted_person"
        if person in reachable:
            return "generation_limit"
        if person in unrestricted:
            return "privacy_barrier"
        return "no_directional_path"

    people = [{"person": p, "shared": ids.get(p), "reason": person_reason(p)}
              for p in tree.people]
    families = []
    for fid, members in tree.source_members.items():
        rows = []
        for person, role, blocked_link in members:
            reason = person_reason(person)
            if fid in tree.restricted_families:
                reason = "restricted_family"
            elif blocked_link:
                reason = blocked_link
            elif reason == "included" and fid not in fids:
                reason = "family_not_traversed"
            rows.append({"person": person, "role": role, "reason": reason})
        families.append({"family": fid, "shared": fids.get(fid), "members": rows})
    before = field_counts(roots)
    after = field_counts(parse(public))
    seen = {p["reason"] for p in people} | {m["reason"] for f in families for m in f["members"]}
    return {"people": people, "families": families, "reason_key": {k: v for k, v in REASONS.items() if k in seen},
            "omitted_path_counts": dict(sorted((k, before[k]) for k in before.keys() - after.keys())),
            "public_path_counts": dict(sorted(after.items()))}


def load_ledger(data):
    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ParcelError("审计 JSON 含重复字段")
            result[key] = value
        return result

    try:
        ledger = json.loads(data, object_pairs_hook=unique_fields)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ParcelError("审计 JSON 无效或含重复字段") from exc
    if not isinstance(ledger, dict):
        raise ParcelError("审计须为 JSON 对象")
    return ledger


def replay(source, actual, ledger):
    digest = hashlib.sha256(source).hexdigest()
    if ledger.get("source_sha256") != digest:
        raise ParcelError("源家谱与审计的 SHA-256 不匹配")
    if ledger.get("profile") not in ("kin-parcel/1", "kin-parcel/2"):
        raise ParcelError("审计版本无法回放")
    seeds = ledger.get("seed")
    private = ledger.get("explicit_private")
    masked = ledger.get("mask_names", [])
    direction, generations = ledger.get("direction"), ledger.get("generations")
    for values in (seeds, private, masked):
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise ParcelError("审计中的人员列表无效")
    if not seeds or direction not in ("ancestors", "descendants") or type(generations) is not int:
        raise ParcelError("审计中的种子、方向或代数无效")
    roots = parse(source)
    tree = model(roots)
    expected, rebuilt = render(tree, seeds, private, direction, generations, digest, masked)
    if json.dumps(ledger, sort_keys=True) != json.dumps(rebuilt, sort_keys=True):
        raise ParcelError("按原件及策略重建的审计与存档不符，请核对编号、排除清单和哈希")
    if expected != actual:
        raise ParcelError("按原件及策略重建的分享件与交付字节不同")
    return {"source_sha256": digest, "reopen": verify(actual), "audit_replayed": True,
            "private_review": explain(roots, tree, actual, ledger)}
