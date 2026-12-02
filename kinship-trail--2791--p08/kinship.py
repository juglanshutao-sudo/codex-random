"""Trace family-qualified GEDCOM relationships with reciprocal pointer evidence."""
import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict, deque
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path


@dataclass
class Node:
    line: int
    tag: str
    value: str
    raw: str
    children: list = field(default_factory=list)

    def all(self, tag):
        return [node for node in self.children if node.tag == tag]

    def first(self, tag, default=""):
        return next((n.value for n in self.children if n.tag == tag), default)


def read_records(data):
    records = {}
    anonymous = []
    stack = []
    count = 0
    for line, raw in enumerate(re.split(r"\r\n|\r|\n", data.decode("utf-8-sig")), 1):
        if not raw.strip():
            continue
        match = re.fullmatch(r"(\d{1,2}) (?:(@[^@\s]+@) )?([\w-]+)(?: (.*))?", raw)
        if not match:
            raise ValueError(f"line {line}: malformed GEDCOM")
        level, ident, tag, value = match.groups()
        level = int(level)
        if level > len(stack) or (level and ident):
            raise ValueError(f"line {line}: invalid level or nested record identifier")
        node = Node(line, tag, value or "", raw)
        del stack[level:]
        if stack:
            stack[-1].children.append(node)
        else:
            count += 1
            if ident:
                if ident in records or ident == "@VOID@":
                    raise ValueError(f"line {line}: ambiguous or reserved identifier {ident}")
                records[ident] = node
            elif tag in ("INDI", "FAM"):
                anonymous.append(node)
        stack.append(node)
    if not count:
        raise ValueError("empty GEDCOM")
    return records, anonymous


def evidence(nodes):
    return [{"line": n.line, "text": n.raw} for n in sorted(
        {n.line: n for n in nodes}.values(), key=lambda node: node.line)]


class Tree:
    def __init__(self, data):
        self.records, self.anonymous = read_records(data)
        self.people = {key: n.first("NAME", key) for key, n in self.records.items()
                       if n.tag == "INDI"}
        self.families = {key: n for key, n in self.records.items() if n.tag == "FAM"}
        self.graph = defaultdict(list)
        self.diagnostics = []
        self.citations = self.index_adoption_citations()
        self.links = 0
        # Index each side independently. An unmatched side remains available for audit.
        sides = [defaultdict(list), defaultdict(list)]
        for ident, record in self.records.items():
            family_side = record.tag == "FAM"
            tags = ("HUSB","WIFE","CHIL") if family_side else ("FAMS","FAMC")
            if record.tag not in ("INDI", "FAM"):
                continue
            targets = self.people if family_side else self.families
            for n in record.children:
                if n.tag not in tags or n.value == "@VOID@":
                    continue
                if n.value not in targets:
                    self.issue(n, "unresolved", f"{ident} {n.tag} → {n.value}")
                    continue
                role = "child" if n.tag in ("CHIL", "FAMC") else "partner"
                fam, person = (ident,n.value) if family_side else (n.value,ident)
                sides[family_side][(fam,person,role)].append(n)
        groups = defaultdict(lambda: {"child": [], "partner": []})
        for key in sorted(sides[0].keys() | sides[1].keys()):
            fam, person, role = key
            left, right = (side.get(key, []) for side in sides)
            if not left or not right:
                for n in left + right:
                    self.issue(n, "missing_reciprocal", f"{person} ↔ {fam} ({role})")
                continue
            if len(left) > 1 or len(right) > 1:
                self.issue((left[1:] or right[1:])[0], "repeated_membership", f"{person} ↔ {fam}")
            if role == "child" and any(n.first("STAT").upper() == "DISPROVEN" for n in left):
                self.issue(left[0], "disproven", f"{person} ↔ {fam}")
                continue
            groups[fam][role].append((person, left, right))
        for fam, group in groups.items():
            for a, b in combinations(group["partner"], 2):
                self.add(a[0], b[0], "partner", "partner", fam, a[1]+a[2]+b[1]+b[2])
            for parent, pl, pr in group["partner"]:
                for child, cl, cr in group["child"]:
                    if parent == child:
                        self.issue(cr[0], "self_parent", f"{child} ∈ {fam}")
                        continue
                    detail, extra, citations = self.qualification(fam, child, cl, pr)
                    self.add(parent, child, "to_child", "to_parent", fam,
                             pl+pr+cl+cr+extra, detail, citations)
        self.audit_ancestry()
        self.diagnostics.sort(key=lambda d: (d["line"],d["code"]))

    def issue(self, node, code, message):
        self.diagnostics.append({"line":node.line,"code":code,"detail":message,"text":node.raw})

    def index_adoption_citations(self):
        citations = {}
        for ident in self.people:
            for event in self.records[ident].all("ADOP"):
                resolved = []
                for ref in event.all("SOUR"):
                    if ref.value == "@VOID@":
                        continue
                    source = self.records.get(ref.value)
                    if source is None:
                        self.issue(ref, "citation_unresolved", f"{ident} ADOP → {ref.value}")
                    elif source.tag != "SOUR":
                        self.issue(ref, "citation_wrong_type",
                                   f"{ident} ADOP → {ref.value} ({source.tag})")
                    else:
                        resolved.append((ref, source))
                citations[event.line] = resolved
        return citations

    def qualification(self, fam, child, memberships, parent_roles):
        extra = [n for m in memberships for n in m.children if n.tag in ("PEDI","STAT")]
        values = {n.value.upper() for n in extra if n.tag == "PEDI" and n.value}
        adopted = False
        specific_event = False
        citations = []
        roles = {n.tag for n in parent_roles}
        for event in self.records[child].all("ADOP"):
            for link in event.all("FAMC"):
                if link.value != fam:
                    continue
                selectors = link.all("ADOP")
                # Missing selector provides no evidence naming a particular partner.
                named = {s.value.upper() for s in selectors}
                if named:
                    specific_event = True
                extra.extend([event, link, *selectors])
                if named & (roles | {"BOTH"}):
                    adopted = True
                    for ref, source in self.citations[event.line]:
                        scope = [event, link, *selectors]
                        cited = [ref, *ref.all("PAGE"), source, *source.all("TITL")]
                        citations.append({"source":ref.value, "line":ref.line,
                                          "title":source.first("TITL"), "page":ref.first("PAGE"),
                                          "evidence":evidence(scope + cited)})
        if specific_event and not adopted:
            values.discard("ADOPTED")
        if adopted:
            values.add("ADOPTED")
        if len(values) > 1:
            self.issue(memberships[0], "conflicting_pedigree",
                       f"{child} ↔ {fam}: {' / '.join(sorted(values))}")
        pedigree = " / ".join(sorted(values)) or "UNSPECIFIED"
        return pedigree, extra, citations

    def add(self, a, b, forward, reverse, fam, nodes, pedigree=None, citations=None):
        self.links += 1
        common = {"family":fam, "pedigree":pedigree, "evidence":evidence(nodes),
                  "citations":citations or []}
        for source, target, kind in ((a,b,forward),(b,a,reverse)):
            self.graph[source].append({"from": source, "to":target, "type":kind, **common})

    def audit_ancestry(self):
        """Report DFS back edges only on directed parent-to-child relationships."""
        finished = set()
        for root in self.people:
            if root in finished:
                continue
            active = {root: 0}
            stack = [(root, iter(self.graph[root]))]
            while stack:
                person, edges = stack[-1]
                edge = next(edges, None)
                if edge is None:
                    finished.add(person)
                    del active[person]
                    stack.pop()
                    continue
                child = edge["to"]
                if edge["type"] != "to_child" or child in finished:
                    continue
                if child in active:
                    route = [p for p, _ in stack[active[child]:]] + [child]
                    witness = next(n for n in self.families[edge["family"]].all("CHIL")
                                   if n.value == child)
                    self.issue(witness, "ancestry_cycle", " → ".join(route))
                else:
                    active[child] = len(stack)
                    stack.append((child, iter(self.graph[child])))

    def paths(self, start, end, limit):
        for value in (start, end):
            if value not in self.people:
                raise ValueError(f"unknown individual {value}")
        distance = {start: 0}
        counts = {start: 1}
        previous = defaultdict(list)
        queue = deque([start])
        while queue:
            person = queue.popleft()
            depth = distance[person]
            if end in distance and depth >= distance[end]:
                break
            for edge in self.graph[person]:
                nxt = edge["to"]
                if nxt not in distance:
                    distance[nxt] = depth + 1
                    counts[nxt] = 0
                    queue.append(nxt)
                if distance[nxt] == depth + 1:
                    previous[nxt].append(edge)
                    counts[nxt] += counts[person]
        paths = []
        if end in distance:
            # Iterative backtracking avoids recursion limits on long lineages.
            trail = []
            stack = [(end,iter(previous[end]))]
            while stack and len(paths) < limit:
                person, edges = stack[-1]
                if person == start:
                    paths.append(list(reversed(trail)))
                edge = next(edges,None)
                if edge is None:
                    stack.pop()
                    if trail:
                        trail.pop()
                else:
                    trail.append(edge)
                    stack.append((edge["from"],iter(previous[edge["from"]])))
        return {"start":start, "end":end, "distance":distance.get(end),
                "total_paths":counts.get(end,0), "truncated":counts.get(end,0)>limit,
                "paths":paths}


def display(result, people):
    print(f"文件 {result['file']}   SHA-256 {result['sha256']}")
    if "paths" in result:
        print(f"{result['start']} {people[result['start']]} → {result['end']} {people[result['end']]}")
        print(f"最短步数 {result['distance'] if result['distance'] is not None else '无可达路径'}"
              f"   共 {result['total_paths']} 条，显示 {len(result['paths'])} 条")
        for i, path in enumerate(result["paths"],1):
            print(f"路径 {i}")
            for e in path:
                kind = {"partner":"家庭伴侣","to_child":"至子女","to_parent":"至家长"}[e["type"]]
                print(f"  {e['from']} {kind} → {e['to']} {people[e['to']]} "
                      f"({e['family']} {e['pedigree'] or ''})")
                for line in e["evidence"]:
                    print(f"    L{line['line']}  {line['text']}")
                for c in e["citations"]:
                    print(f"    收养事件引文 L{c['line']} {c['source']} {c['title']} p.{c['page']}")
                    for row in c["evidence"]:
                        print(f"      L{row['line']}  {row['text']}")
    elif isinstance(result["people"],dict):
        for ident, name in result["people"].items():
            print(f"{ident}  {name}")
    else:
        print(f"{result['people']} 人，{result['families']} 个家庭，{result['links']} 条双向核对关系")
    for row in result.get("anonymous_records", []):
        print(f"  无 ID 记录 L{row['line']} {row['tag']} {row['name']}（仅计入审计）")
    print(f"诊断 {len(result['diagnostics'])} 项")
    for d in result["diagnostics"]:
        print(f"  L{d['line']} {d['code']}  {d['detail']}  {d['text']}")


def main():
    parser = argparse.ArgumentParser(description="从 GEDCOM 查带行号的最短亲缘关系与指针诊断")
    subs = parser.add_subparsers(dest="command",required=True)
    for name in ("people","audit","path"):
        command = subs.add_parser(name)
        command.add_argument("file",type=Path)
        command.add_argument("--json",action="store_true")
        if name == "path":
            command.add_argument("start")
            command.add_argument("end")
            command.add_argument("--limit",type=int,default=20,help="最多展示多少条等长路径")
    args = parser.parse_args()
    try:
        data = args.file.read_bytes()
        tree = Tree(data)
        result = {"file":str(args.file),"sha256":hashlib.sha256(data).hexdigest(),
                  "diagnostics":tree.diagnostics}
        if tree.anonymous:
            result["anonymous_records"] = [{"line":n.line, "tag":n.tag, "name":n.first("NAME")}
                                           for n in tree.anonymous]
        if args.command == "path":
            if args.limit < 1:
                raise ValueError("--limit must be positive")
            start, end = [s if s.startswith("@") else f"@{s}@" for s in (args.start,args.end)]
            result.update(tree.paths(start,end,args.limit))
        elif args.command == "people":
            result["people"] = tree.people
        else:
            result.update(people=len(tree.people) + sum(n.tag == "INDI" for n in tree.anonymous),
                          families=len(tree.families) + sum(n.tag == "FAM" for n in tree.anonymous),
                          links=tree.links)
        if args.json:
            print(json.dumps(result,ensure_ascii=False,indent=2))
        else:
            display(result,tree.people)
    except (OSError,ValueError) as exc:
        parser.exit(2,f"输入错误 {exc}\n")


if __name__ == "__main__":
    main()
