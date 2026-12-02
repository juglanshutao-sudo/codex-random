"""Only corroborated links marked as family at birth enter the chronology graph."""
from collections import defaultdict
from bounds import Edge


def strongly_connected(edges):
    # Iterative Kosaraju, including unusually deep imported pedigrees.
    forward, reverse = defaultdict(list), defaultdict(list)
    for edge in edges:
        forward[edge.left].append(edge.right)
        reverse[edge.right].append(edge.left)
    seen, order = set(), []
    for start in sorted(forward):
        if start in seen:
            continue
        stack = [(start, False)]
        while stack:
            node, leaving = stack.pop()
            if leaving:
                order.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((n, False) for n in forward.get(node, ()) if n not in seen)
    component = {}
    for root in reversed(order):
        if root in component:
            continue
        stack = [root]
        while stack:
            node = stack.pop()
            if node not in component:
                component[node] = root
                stack.extend(reverse.get(node, ()))
    return component


def family_edges(records, note):
    edges = []
    matched = set()
    for fam in (r for r in records.values() if r.tag == "FAM"):
        adults, children = [], []
        for row in (r for r in fam.children if r.tag in ("HUSB", "WIFE", "CHIL")):
            person = records.get(row.value)
            if person is None or person.tag != "INDI":
                note("unresolved-person", [row.line], f"{fam.xref} → {row.value}")
                continue
            tag = "FAMC" if row.tag == "CHIL" else "FAMS"
            back = [r for r in person.sub(tag) if r.value == fam.xref]
            matched.update(b.line for b in back)
            lines = [row.line, *(b.line for b in back)]
            if len(back) != 1:
                note("ambiguous-link", lines, f"{fam.xref} ↔ {person.xref} 反向引用缺失或重复")
                continue
            if len(fam.sub(row.tag)) > 1 and row.tag != "CHIL":
                note("ambiguous-parent-role", lines, f"{fam.xref} 重复 {row.tag}")
                continue
            if row.tag != "CHIL":
                adults.append((person.xref, lines))
                continue
            pedi, stat = back[0].sub("PEDI"), back[0].sub("STAT")
            lines.extend(r.line for r in pedi + stat)
            if [r.value.upper() for r in pedi] != ["BIRTH"] or any(r.value.upper() != "PROVEN" for r in stat):
                note("unconfirmed-birth-family", lines, f"{person.xref} → {fam.xref} 出生时家庭关系未确立")
                continue
            candidate_links = [link for link in person.sub("FAMC")
                               if any(p.value.upper() == "BIRTH" for p in link.sub("PEDI"))]
            if len(candidate_links) > 1:
                note("competing-birth-families", [link.line for link in candidate_links],
                     f"{person.xref} 有多个出生时家庭，暂停关系推断")
                continue
            children.append((person.xref, lines))
        for adult, a_lines in adults:
            for child, c_lines in children:
                edges.append(Edge(adult + ".BIRT", child + ".BIRT", "birth-family",
                                  tuple(sorted({fam.line, *a_lines, *c_lines}))))
    for person in (r for r in records.values() if r.tag == "INDI"):
        for row in person.sub("FAMC") + person.sub("FAMS"):
            if row.line not in matched:
                note("unresolved-family-link", [row.line], f"{person.xref} → {row.value}")
    parts = strongly_connected(edges)
    kept = {}
    for edge in edges:
        if parts[edge.left] == parts[edge.right]:
            note("ancestry-cycle", edge.lines, f"{edge.left} → {edge.right} 涉及亲属循环，排除该边")
        else:
            kept.setdefault(edge, None)
    return list(kept)
