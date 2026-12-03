"""Kin Parcel's local GEDCOM 7.0 selection and sharing profile."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
import hashlib
import json
import re


class ParcelError(ValueError):
    pass


XREF = r"@[A-Z0-9_]+@"
LINE = re.compile(rf"(0|[1-9][0-9]*) (?:({XREF}) )?([A-Z][A-Z0-9_]*|_[A-Z0-9_]+)(?: (.+))?")
BANNED = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ufffe\uffff]")
ENUM = {"PEDI": {"ADOPTED", "BIRTH", "FOSTER", "SEALING", "OTHER"},
        "STAT": {"PROVEN", "CHALLENGED", "DISPROVEN"}}


@dataclass
class Node:
    tag: str
    value: str
    xref: str
    line: int
    children: list[Node] = field(default_factory=list)

    def fields(self, tag):
        return [child for child in self.children if child.tag == tag]


def reject(node, message):
    raise ParcelError(f"第 {node.line} 行（{node.tag}）{message}")


def parse(data):
    try:
        s = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError as exc:
        raise ParcelError("仅支持 UTF-8 编码的 GEDCOM 7.0 文件") from exc
    if s.endswith("\n"):
        s = s[:-1]
    stack, roots, xrefs = [], [], set()
    for number, line in enumerate(s.split("\n"), 1):
        m = LINE.fullmatch(line)
        if not m or BANNED.search(line):
            raise ParcelError(f"第 {number} 行的语法或字符无效")
        level_text, ref, tag, value = m.groups()
        if len(level_text) > len(str(len(stack))) or int(level_text) > len(stack):
            raise ParcelError(f"第 {number} 行出现层级跳跃")
        level = int(level_text)
        node = Node(tag, value or "", ref or "", number)
        if ref:
            if level or ref == "@VOID@" or ref in xrefs:
                reject(node, "标识符重复、保留或位于子结构中")
            xrefs.add(ref)
        stack[level:] = []
        (stack[-1].children if stack else roots).append(node)
        stack.append(node)
    if len(roots) < 2 or roots[0].tag != "HEAD" or roots[-1].tag != "TRLR":
        raise ParcelError("文件必须以 HEAD 开始，以 TRLR 结束")
    if any(r.tag in ("HEAD", "TRLR") for r in roots[1:-1]):
        raise ParcelError("文件内出现额外的 HEAD 或 TRLR")
    head, trailer = roots[0], roots[-1]
    if head.xref or head.value or trailer.xref or trailer.value or trailer.children:
        raise ParcelError("HEAD 或 TRLR 结构错误")
    version_container = head.fields("GEDC")
    versions = version_container[0].fields("VERS") if len(version_container) == 1 else []
    if len(versions) != 1 or not re.fullmatch(r"7\.0(?:\.\d+)?", versions[0].value):
        raise ParcelError("请将源文件导出为 UTF-8 GEDCOM 7.0.x")
    return roots


@dataclass
class Tree:
    people: dict
    families: dict
    edges: dict
    parents_of: dict
    children_of: dict
    restricted_people: set
    restricted_families: set
    dropped: Counter
    source_members: dict


def model(roots):
    people, families, ends, starts = {}, {}, {}, {}
    private_p, private_f, dropped = set(), set(), Counter()
    for r in roots[1:-1]:
        if r.tag not in {"INDI", "FAM"}:
            dropped["other_records"] += 1
            continue
        if not r.xref or r.value:
            reject(r, "记录必须有标识符且无记录值")
        if r.tag == "INDI":
            if r.fields("RESN"):
                private_p.add(r.xref)
            name = None
            for n in r.fields("NAME"):
                if (not n.value or n.fields("CONT") or n.fields("RESN") or
                        n.value.startswith("@") and not n.value.startswith("@@") or
                        n.value.count("/") not in {0, 2}):
                    continue
                name = n.value
                break
            people[r.xref] = name
            for n in r.children:
                if n.tag not in {"FAMC", "FAMS"}:
                    continue
                if n.value == "@VOID@":
                    dropped["void_pointers"] += 1
                    continue
                key = (n.value, r.xref)
                if key in starts:
                    reject(n, "同一人与家庭有重复指针")
                flags = {}
                for tag, values in ENUM.items():
                    matches = n.fields(tag)
                    if not matches:
                        continue
                    if n.tag != "FAMC" or len(matches) != 1 or matches[0].value not in values:
                        reject(n, f"无法保真读取 {tag}")
                    flags[tag] = matches[0].value
                starts[key] = (n, flags)
        else:
            families[r.xref] = []
            if r.fields("RESN"):
                private_f.add(r.xref)
            roles = Counter()
            for n in r.children:
                if n.tag not in {"CHIL", "HUSB", "WIFE"}:
                    continue
                roles[n.tag] += 1
                if n.tag != "CHIL" and roles[n.tag] > 1:
                    reject(n, "同一家庭中伴侣槽位重复")
                if n.value == "@VOID@":
                    dropped["void_pointers"] += 1
                    continue
                key = (r.xref, n.value)
                if key in ends:
                    reject(n, "同一家庭多次引用同一人")
                ends[key] = n

    edges, parents_of, children_of = {}, defaultdict(list), defaultdict(list)
    source_members = {fid: [] for fid in families}
    for key, (n, flags) in starts.items():
        fid, person = key
        if fid not in families:
            reject(n, f"家庭 {fid} 缺失")
        if key not in ends:
            if n.tag == "FAMC" and flags.get("STAT") in {"DISPROVEN", "CHALLENGED"}:
                dropped["uncertain_links"] += 1
                source_members[fid].append((person, "FAMC", "uncertain_link"))
                continue
            reject(n, f"家庭 {fid} 缺少反向成员指针")
    for key, n in ends.items():
        fid, person = key
        if person not in people or key not in starts:
            reject(n, f"人员 {person} 缺失或没有反向家庭指针")
        inverse, flags = starts[key]
        if inverse.tag != ("FAMC" if n.tag == "CHIL" else "FAMS"):
            reject(n, f"人员 {person} 的反向角色不匹配")
        if flags.get("STAT") in {"DISPROVEN", "CHALLENGED"}:
            source_members[fid].append((person, n.tag, "uncertain_link"))
            dropped["uncertain_links"] += 1
            continue
        if n.fields("RESN") or inverse.fields("RESN"):
            source_members[fid].append((person, n.tag, "restricted_link"))
            dropped["restricted_links"] += 1
            continue
        source_members[fid].append((person, n.tag, None))
        edges[key] = (n.tag, flags)
        families[fid].append(person)
        (parents_of if n.tag == "CHIL" else children_of)[person].append(fid)
    return Tree(people, families, edges, parents_of, children_of, private_p, private_f, dropped, source_members)


def select(tree, seeds, private, direction, generations):
    if generations < 0:
        raise ParcelError("代数应为非负整数")
    for ref in set(seeds) | set(private):
        if ref not in tree.people:
            raise ParcelError(f"未找到人员 {ref}，请用 list 查看源文件标识")
    blocked = set(private) | tree.restricted_people
    if blocked.intersection(seeds):
        raise ParcelError("种子被标为隐私，请更换种子或检查排除名单")
    return walk(tree, seeds, direction, generations, blocked, tree.restricted_families)


def walk(tree, seeds, direction, generations, blocked, blocked_families):
    asc = direction == "ancestors"
    index = tree.parents_of if asc else tree.children_of
    distance = dict.fromkeys(seeds, 0)
    todo, scanned, used = deque(distance), set(), set()
    while todo:
        person = todo.popleft()
        depth = distance[person]
        if depth >= generations:
            continue
        for fid in index.get(person, ()):
            if fid in scanned or fid in blocked_families:
                continue
            scanned.add(fid)
            for other in tree.families[fid]:
                role, _ = tree.edges[(fid, other)]
                if (role == "CHIL") == asc or other in blocked:
                    continue
                used.add(fid)
                if other not in distance:
                    distance[other] = depth + 1
                    todo.append(other)
    return distance, used


def render(tree, seeds, private, direction, generations, source_digest, mask_names=()):
    masked = set(mask_names)
    unknown = masked.difference(tree.people)
    if unknown:
        raise ParcelError(f"待隐去姓名的人员不存在：{', '.join(sorted(unknown))}")
    depth, active = select(tree, seeds, private, direction, generations)
    ids = {old: f"@I{i}@" for i, old in enumerate((r for r in tree.people if r in depth), 1)}
    fids = {old: f"@F{i}@" for i, old in enumerate((r for r in tree.families if r in active), 1)}
    links = defaultdict(list)
    family_lines = []
    for f, new_f in fids.items():
        family_lines.append(f"0 {new_f} FAM")
        for p in tree.families[f]:
            if p not in ids:
                continue
            role, flags = tree.edges[f, p]
            family_lines.append(f"1 {role} {ids[p]}")
            links[p].append(f"1 {'FAMC' if role == 'CHIL' else 'FAMS'} {new_f}")
            links[p].extend(f"2 {tag} {value}" for tag, value in flags.items())
    lines = ["0 HEAD", "1 GEDC", "2 VERS 7.0"]
    for p, new_p in ids.items():
        name = f"Person {new_p.strip('@')}" if p in masked else tree.people[p] or "Unnamed"
        lines.extend([f"0 {new_p} INDI", f"1 NAME {name}"])
        lines.extend(links[p])
    data = ("\n".join(lines + family_lines + ["0 TRLR"]) + "\n").encode()
    ledger = {"profile": "kin-parcel/1", "source_sha256": source_digest,
              "parcel_sha256": hashlib.sha256(data).hexdigest(), "seed": sorted(set(seeds)),
              "direction": direction, "generations": generations, "explicit_private": sorted(set(private)),
              "record_restrictions": {"people": sorted(tree.restricted_people), "families": sorted(tree.restricted_families)},
              "included": [{"original": p, "shared": new, "generation": depth[p]} for p, new in ids.items()],
              "family_map": fids, "source_counts": {"people": len(tree.people), "families": len(tree.families)},
              "omitted": dict(sorted(tree.dropped.items()))}
    if masked:
        ledger["profile"] = "kin-parcel/2"
        ledger["mask_names"] = sorted(masked)
    return data, ledger


def verify(data):
    """Reject every path outside the export profile, then check all reverse edges."""
    roots = parse(data)
    allowed = {"HEAD": {"GEDC"}, "HEAD.GEDC": {"VERS"}, "INDI": {"NAME", "FAMC", "FAMS"},
               "INDI.FAMC": {"PEDI", "STAT"}, "FAM": {"HUSB", "WIFE", "CHIL"}}
    def visit(node, path):
        for child in node.children:
            if child.tag not in allowed.get(path, set()):
                reject(child, "字段超出分享白名单")
            visit(child, path + "." + child.tag)
    for r in roots:
        if r.tag not in {"HEAD", "TRLR", "INDI", "FAM"}:
            reject(r, "记录超出分享白名单")
        visit(r, r.tag)
        if r.tag in {"INDI", "FAM"}:
            pattern = r"@I[1-9][0-9]*@" if r.tag == "INDI" else r"@F[1-9][0-9]*@"
            if not re.fullmatch(pattern, r.xref):
                reject(r, "分享标识符格式错误")
        if r.tag == "INDI" and len(r.fields("NAME")) != 1:
            reject(r, "分享人物应有一个显示名")
    if roots[0].fields("GEDC")[0].value or roots[0].fields("GEDC")[0].fields("VERS")[0].value != "7.0":
        raise ParcelError("分享文件头应声明 GEDCOM 7.0")
    tree = model(roots)
    if not tree.people or any(name is None for name in tree.people.values()):
        raise ParcelError("分享文件缺少人物或包含无效的姓名")
    if tree.dropped:
        raise ParcelError("分享关系包含不确定或空指针")
    for fid, members in tree.families.items():
        roles = {tree.edges[fid, p][0] for p in members}
        if "CHIL" not in roles or not roles.intersection({"WIFE", "HUSB"}):
            raise ParcelError("分享家庭缺少跨代成员")
    return {"people": len(tree.people), "families": len(tree.families), "membership_edges": len(tree.edges),
            "sha256": hashlib.sha256(data).hexdigest()}


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
