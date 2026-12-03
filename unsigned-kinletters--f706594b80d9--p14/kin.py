"""Kinship word and evidence evaluation for the three post bags."""
import json
from pathlib import Path

ATLAS = json.loads(Path(__file__).with_name("atlas.json").read_text(encoding="utf-8"))


class Family:
    def __init__(self, rows):
        self.parent = {name: parent for name, _, parent in rows}
        self.born = {name: year for name, year, _ in rows}

    def lineage(self, name):
        line = [name]
        while self.parent[line[-1]] is not None:
            line.append(self.parent[line[-1]])
        return line

    def path(self, writer, reader):
        left, right = self.lineage(writer), self.lineage(reader)
        hinge = next(member for member in left if member in right)
        return left[:left.index(hinge)] + [hinge] + right[:right.index(hinge)][::-1]

    def word(self, writer, reader, rule):
        if writer == reader:
            return None
        w_line, r_line = self.lineage(writer), self.lineage(reader)
        same_level = len(w_line) == len(r_line)
        if rule in ("layer", "birth"):
            if same_level:
                return None
            earlier = len(r_line) < len(w_line) if rule == "layer" else self.born[reader] < self.born[writer]
            return "aru" if earlier else "edo"
        if rule in ("personal", "branch"):
            if not same_level:
                return None
            left, right = writer, reader
            if rule == "branch" and self.parent[left] != self.parent[right]:
                left, right = self.parent[left], self.parent[right]
            return "sai" if self.born[right] < self.born[left] else "nov"
        if rule == "house":
            near = reader in w_line or writer in r_line or self.parent[writer] == self.parent[reader]
        elif rule == "range":
            near = len(self.path(writer, reader)) - 1 <= 3
        else:
            raise ValueError(f"未知规则 {rule}")
        return "li" if near else "var"

    def first_conflict(self, rule, letters):
        return next((card for card in letters if self.word(card[0], card[1], rule) != card[2]), None)

    def mismatch(self, name, fragments, rules):
        for writer, axis, word, _ in fragments:
            predicted = self.word(writer, name, rules[axis])
            if predicted != word:
                return writer, word, predicted
        return None


def tree(rows):
    family = Family(rows)
    def walk(name, stem, joint):
        lines = [f"{stem}{joint}{name} · {family.born[name]}"]
        children = [child for child, parent in family.parent.items() if parent == name]
        for i, child in enumerate(children):
            nextstem = stem + ("   " if joint == "└─ " else "│  " if joint else "")
            lines += walk(child, nextstem, "└─ " if i + 1 == len(children) else "├─ ")
        return lines
    return walk(next(n for n,p in family.parent.items() if p is None), "", "")


def full_word(family, writer, reader, rules):
    axis = int(len(family.lineage(writer)) == len(family.lineage(reader)))
    return family.word(writer, reader, rules[axis]) + "·" + family.word(writer, reader, rules[2])


def reading(rules, recipients):
    train = Family(ATLAS["training"])
    for i, (chapter, recipient) in enumerate(zip(ATLAS["chapters"], recipients), 1):
        yield f"\n卷 {i}　{chapter['object']} ／ {chapter['destination']}"
        for kind in ("letters", "queries"):
            for writer, reader, term, _ in chapter[kind]:
                yield f"  {writer} → {reader}　{full_word(train, writer, reader, rules)}　〔留字 {term}〕"
        destination = Family(chapter["family"])
        for writer, _, term, _ in chapter["fragments"]:
            path = " → ".join(destination.path(writer, recipient))
            yield f"  落款 {writer} → {recipient}　{full_word(destination, writer, recipient, rules)}　〔留字 {term}〕　家谱路径 {path}"
