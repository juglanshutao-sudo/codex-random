"""A small lossless markup for rotating author-selected Chinese word classes."""

import copy
import hashlib
import json
from dataclasses import dataclass
from math import lcm
from pathlib import Path
import unicodedata


class ManuscriptError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise ManuscriptError(message)


def single_line(value, label):
    require(isinstance(value, str) and len(value) > 0, f"{label} 必须是一行非空文本")
    require(all(not unicodedata.category(c) in {"Cc", "Cs", "Zl", "Zp"} and c not in "\ufffe\uffff" for c in value),
            f"{label} 含控制字符、换行或无效码位")
    return value


RESERVED = frozenset(r"{}|\\")


def quote(word):
    return "".join(("\\" if c in RESERVED else "") + c for c in word)


@dataclass(frozen=True)
class Piece:
    raw: str
    visible: str
    group: str | None = None
    protected: bool = False


def scan(line, lexicon):
    pieces = []
    index = 0

    def escape(at):
        require(at + 1 < len(line) and line[at + 1] in RESERVED,
                f"第 {at + 1} 字的转义无效")
        return line[at + 1]

    while index < len(line):
        start = index
        if line[index] != "{":
            literal = []
            while index < len(line) and line[index] != "{":
                c = line[index]
                require(c != "}", f"第 {index + 1} 字有多余的右括号")
                if c == "\\":
                    c = escape(index)
                    index += 1
                literal.append(c)
                index += 1
            pieces.append(Piece(line[start:index], "".join(literal)))
            continue

        index += 1
        group = None
        protected = line.startswith("!", index)
        if protected:
            index += 1
        else:
            sep = line.find("|", index)
            require(sep >= 0 and line[index:sep].isidentifier(),
                    f"第 {start + 1} 字的槽位须写作 {{词类|词}}")
            group = line[index:sep]
            require(group in lexicon, f"未知词类「{group}」")
            index = sep + 1
        visible = []
        while index < len(line) and line[index] != "}":
            c = line[index]
            if c == "\\":
                c = escape(index)
                index += 1
            else:
                require(c not in "{|", f"第 {index + 1} 字须用反斜线转义")
            visible.append(c)
            index += 1
        require(index < len(line), f"第 {start + 1} 字的左括号未闭合")
        index += 1
        word = "".join(visible)
        require(word, f"第 {start + 1} 字的槽位为空")
        if group:
            require(word in lexicon[group], f"词类「{group}」未收录「{word}」")
        pieces.append(Piece(line[start:index], word, group, protected))
    return pieces


def validate(book):
    fields = {"format", "title", "imprint", "phase", "titles", "lexicon", "stanzas"}
    require(isinstance(book, dict) and set(book) == fields, f"稿件字段须为 {', '.join(sorted(fields))}")
    require(book["format"] == "room-inventory/1", "未知稿件版本")
    for key in ["title", "imprint"]:
        single_line(book[key], key)
    require(type(book["phase"]) is int, "phase 须为整数")
    lexicon = book["lexicon"]
    require(isinstance(lexicon, dict) and lexicon, "lexicon 须为非空词类字典")
    for group, words in lexicon.items():
        require(group.isidentifier(), f"词类名「{group}」须为标识符")
        require(isinstance(words, list) and len(words) >= 2, f"词类「{group}」至少需两词")
        for word in words:
            single_line(word, group)
        require(len(set(words)) == len(words), f"词类「{group}」含重复词")
    require(isinstance(book["titles"], dict), "titles 须为相位名映射")
    for phase, name in book["titles"].items():
        require(phase.isascii() and phase.isdecimal() and (phase == "0" or phase[0] != "0"),
                "titles 须用标准非负整数字符串作键")
        single_line(name, "相位名")
    require(isinstance(book["stanzas"], list) and book["stanzas"], "stanzas 须有至少一节")
    for n, stanza in enumerate(book["stanzas"], 1):
        require(isinstance(stanza, dict) and set(stanza) == {"place", "lines"}, f"第 {n} 节字段错误")
        single_line(stanza["place"], "节名")
        require(isinstance(stanza["lines"], list) and stanza["lines"], f"第 {n} 节无诗行")
        for m, line in enumerate(stanza["lines"], 1):
            try:
                scan(single_line(line, "诗行"), lexicon)
            except ManuscriptError as error:
                raise ManuscriptError(f"第 {n} 节第 {m} 行：{error}") from None
    return book


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"JSON 重复字段「{key}」")
        result[key] = value
    return result


def load(path):
    return validate(json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_pairs))


def canonical(book):
    return json.dumps(book, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(book):
    return hashlib.sha256(canonical(book)).hexdigest()


def shift(book, stride):
    out = copy.deepcopy(book)
    out["phase"] += stride
    for stanza in out["stanzas"]:
        for i, line in enumerate(stanza["lines"]):
            transformed = []
            for p in scan(line, book["lexicon"]):
                if p.group is None:
                    transformed.append(p.raw)
                    continue
                ring = book["lexicon"][p.group]
                word = ring[(ring.index(p.visible) + stride) % len(ring)]
                transformed.append("{" + p.group + "|" + quote(word) + "}")
            stanza["lines"][i] = "".join(transformed)
    return out


def visible(line, book):
    return "".join(p.visible for p in scan(line, book["lexicon"]))


def phase_title(book):
    period = lcm(*(len(ring) for ring in book["lexicon"].values()))
    n = book["phase"] % period
    return book["titles"].get(str(n), f"第 {n} 相")


def reading(book):
    head = [book["title"], phase_title(book)]
    paragraphs = ["\n".join([s["place"], *(visible(line, book) for line in s["lines"])]) for s in book["stanzas"]]
    return "\n\n".join(["\n".join(head), *paragraphs]) + "\n"


def compare(left, right, stride):
    backward = shift(right, -stride)
    report = {
        "stride": stride, "source_sha256": digest(left), "companion_sha256": digest(right),
        "restored_sha256": digest(backward), "forward_equal": shift(left, stride) == right,
        "inverse_equal": backward == left,
    }
    return report
