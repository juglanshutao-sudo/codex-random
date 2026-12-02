"""Read just the GEDCOM 7 structures needed to audit recorded family paths."""
import re
from collections import defaultdict
from dataclasses import dataclass, field

XREF = r"@[A-Z0-9_]+@"
LINE = re.compile(rf"(0|[1-9][0-9]*) (?:({XREF}) )?([A-Z][A-Z0-9_]*|_[A-Z0-9_]+)(?: (.+))?")
BANNED = re.compile(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f\ufffe\uffff]")


class DataError(ValueError):
    pass


@dataclass
class Node:
    tag: str
    value: str
    line: int
    xref: str = ""
    children: list = field(default_factory=list)

    def all(self, tag):
        return [n for n in self.children if n.tag == tag]

    def one(self, tag):
        nodes = self.all(tag)
        if len(nodes) > 1:
            raise DataError(f"行 {nodes[1].line} · {self.tag} 中 {tag} 重复")
        return nodes[0] if nodes else None

    def pointer(self):
        if not re.fullmatch(XREF, self.value):
            raise DataError(f"行 {self.line} · {self.tag} 需要 @ID@ 指针")
        return self.value

    def enum(self, choices):
        if self.value not in choices and not re.fullmatch(r"_[A-Z0-9_]+", self.value):
            raise DataError(f"行 {self.line} · 未知 {self.tag} 值 {self.value!r}")
        return self.value

    def text(self):
        def unescape(value):
            return value[1:] if value.startswith("@@") else value
        return "\n".join(unescape(n.value) for n in [self, *self.all("CONT")])


def records(data):
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DataError(f"无效 UTF-8，字节偏移 {exc.start}") from exc
    lines = re.split(r"\r\n|\r|\n", content)
    if lines[-1] == "":
        lines.pop()
    roots, stack, seen = [], [], set()
    for number, raw in enumerate(lines, 1):
        match = LINE.fullmatch(raw)
        if not match or BANNED.search(raw):
            raise DataError(f"行 {number} · GEDCOM 行格式无效")
        level, xref, tag, value = match.groups()
        if len(level) > len(str(len(stack))) or int(level) > len(stack):
            raise DataError(f"行 {number} · 层级跳跃")
        level = int(level)
        if xref:
            if level or xref in seen or xref == "@VOID@" or tag in ("HEAD", "TRLR"):
                raise DataError(f"行 {number} · 标识重复、保留或位置无效 {xref}")
            seen.add(xref)
        node = Node(tag, value or "", number, xref or "")
        del stack[level:]
        (stack[-1].children if stack else roots).append(node)
        stack.append(node)
    if not roots or roots[0].tag != "HEAD" or roots[-1].tag != "TRLR":
        raise DataError("文件必须以 HEAD 开始、以 TRLR 结束")
    if roots[0].value or roots[-1].value or roots[-1].children or any(
        n.tag in ("HEAD", "TRLR") for n in roots[1:-1]
    ):
        raise DataError("HEAD 或 TRLR 的位置或内容无效")
    gedc = roots[0].one("GEDC")
    version = gedc.one("VERS") if gedc else None
    if not version or not re.fullmatch(r"7\.[0-9]+(?:\.[0-9]+)?", version.value):
        raise DataError("需要 HEAD.GEDC.VERS 7.x")
    return roots, version.value


@dataclass(frozen=True)
class Link:
    family: str
    line: int
    pedigree: str
    status: str
    phrase: str
    adoption_roles: tuple


@dataclass
class Pedigree:
    names: dict
    links: dict
    parents: dict
    children: dict
    child_only: dict
    version: str
    spouse_families: dict = field(default_factory=dict)


def read(data):
    roots, version = records(data)
    names, parents, children = {}, {}, {}
    links, reverse = defaultdict(list), defaultdict(list)
    spouse_families, family_pointers = defaultdict(set), []
    for record in roots:
        # A record without an xref may legally be unreferenced.
        key = record.xref or f"line-{record.line}"
        if record.tag == "INDI":
            name = next(iter(record.all("NAME")), None)
            names[key] = name.text() if name else "（未载姓名）"
            for spouse in record.all("FAMS"):
                family = spouse.pointer()
                spouse_families[key].add(family)
                family_pointers.append((key, "FAMS", family, spouse.line))
            adopters = defaultdict(set)
            for event in record.all("ADOP"):
                for fam in event.all("FAMC"):
                    role = fam.one("ADOP")
                    family = fam.pointer()
                    family_pointers.append((key, "ADOP.FAMC", family, fam.line))
                    adopters[family].add(role.enum({"HUSB", "WIFE", "BOTH"}) if role else "UNSPECIFIED")
            seen = set()
            for ref in record.all("FAMC"):
                family = ref.pointer()
                family_pointers.append((key, "FAMC", family, ref.line))
                if family in seen and family != "@VOID@":
                    raise DataError(f"行 {ref.line} · {key} 多次声明同一家庭 {family}，请先核对")
                seen.add(family)
                p, s = ref.one("PEDI"), ref.one("STAT")
                pedigree = p.enum({"ADOPTED", "BIRTH", "FOSTER", "SEALING", "OTHER"}) if p else "UNSPECIFIED"
                status = s.enum({"PROVEN", "CHALLENGED", "DISPROVEN"}) if s else "UNSPECIFIED"
                phrase = p.one("PHRASE") if p else None
                links[key].append(Link(family, ref.line, pedigree, status,
                                       phrase.text() if phrase else "", tuple(sorted(adopters[family]))))
        elif record.tag == "FAM":
            partners = []
            for role in ("HUSB", "WIFE"):
                ref = record.one(role)
                if ref:
                    partners.append((role, ref.pointer(), ref.line))
            live = [partner for _, partner, _ in partners if partner != "@VOID@"]
            if len(live) != len(set(live)):
                raise DataError(f"行 {record.line} · 同一家庭 {key} 的两个角色指向同一人，请先核对")
            parents[key] = partners
            children[key] = set()
            for child in record.all("CHIL"):
                person = child.pointer()
                children[key].add(person)
                if person != "@VOID@":
                    reverse[person].append((key, child.line))
    for child, kind, family, line in family_pointers:
        if family != "@VOID@" and family not in parents:
            raise DataError(f"行 {line} · {child}.{kind} 指向不存在的家庭 {family}")
    for family, refs in parents.items():
        for role, person, line in refs:
            if person != "@VOID@" and person not in names:
                raise DataError(f"行 {line} · {family}.{role} 指向不存在的人物 {person}")
    child_only = defaultdict(list)
    for child, refs in reverse.items():
        if child not in names:
            raise DataError(f"行 {refs[0][1]} · CHIL 指向不存在的人物 {child}")
        declared = {link.family for link in links[child]}
        child_only[child] = [(fam, line) for fam, line in refs if fam not in declared]
    return Pedigree(names, links, parents, children, child_only, version, spouse_families)
