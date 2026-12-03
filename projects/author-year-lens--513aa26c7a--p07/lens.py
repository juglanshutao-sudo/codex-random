"""An inspectable author–year experiment with two published profiles."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
import os
import re
from pathlib import Path
import sys
import tempfile
import unicodedata

from citeproc_render import Manuscript


def normalized(value, where):
    if not isinstance(value, str):
        raise ValueError(f"{where} must be text")
    if any(unicodedata.category(ch) == "Cc" and ch not in " \t\n\r" for ch in value):
        raise ValueError(f"{where} contains a control character")
    return unicodedata.normalize("NFC", " ".join(value.split()))


def checked_id(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)) or not str(value).strip():
        raise ValueError("expected a nonempty string or integer ID")
    return str(value)


def attach_particle(particle, family):
    """Apostrophe- and hyphen-ending particles attach directly to the surname."""
    particle = particle.replace("'", "’")
    if not particle:
        return family
    separator = "" if particle.endswith(("’", "-")) else " "
    return particle + separator + family


@dataclass(frozen=True)
class Name:
    family: str
    given: str = ""
    literal: bool = False
    non_dropping: str | None = None
    dropping: str | None = None
    given_supplied: bool = True

    def initials(self):
        return " ".join("-".join(part[0] + "." for part in word.split("-"))
                        for word in self.given.split())

    def form(self, level):
        printed_family = self.family.replace("'", "’")
        short = attach_particle(self.non_dropping or "", printed_family)
        if self.literal or level == 0:
            return short
        surname = attach_particle(self.dropping or "", short)
        # Bare and dotted single initials have distinct source evidence but
        # print identically. Other full given-name components keep their text.
        if level == 1:
            prefix = self.initials()
        else:
            prefix = " ".join("-".join(part + "." if len(part) == 1 else part
                                      for part in word.split("-")) for word in self.given.split())
        return " ".join(part for part in (prefix, surname) if part)

    def family_for_comparison(self):
        """CSL matches a newly exposed personal author on its family component."""
        family = self.family.replace("'", "’")
        if self.literal or self.non_dropping is not None:
            return family
        # CSL-JSON can also carry a lowercase particle inside the family field.
        # A separately supplied non-dropping field (even empty) overrides that
        # parsing. Keep the stored family and all punctuation for rendering.
        separators = " ’-"
        for i, char in enumerate(family):
            if char.isupper():
                if i and family[i - 1] in separators:
                    return family[i:]
                break
            if not char.islower() and char not in separators + ".":
                break
        return family

    def evidence_key(self):
        # Explicit non-dropping particles and the same text embedded in the
        # surname share a short form. Dropping particles appear only in long forms.
        return self.form(0), self.given, (self.dropping or "").replace("'", "’")

    def source(self):
        if self.literal:
            return {"literal": self.family}
        result = {"family": self.family}
        if self.given_supplied:
            result["given"] = self.given
        if self.non_dropping is not None:
            result["non-dropping-particle"] = self.non_dropping
        if self.dropping is not None:
            result["dropping-particle"] = self.dropping
        return result


def read_name(obj, where):
    if not isinstance(obj, dict):
        raise ValueError(f"{where} must be a name object")
    extra = set(obj) - {"literal", "family", "given", "non-dropping-particle", "dropping-particle"}
    if extra:
        raise ValueError(f"{where}: unsupported name fields {sorted(extra)}")
    if "literal" in obj:
        if len(obj) != 1:
            raise ValueError(f"{where}: literal and personal fields are mutually exclusive")
        text = normalized(obj["literal"], where)
        if not text:
            raise ValueError(f"{where}: empty literal")
        return Name(text, literal=True)
    family = normalized(obj.get("family", ""), where + ".family")
    if not family:
        raise ValueError(f"{where}: family is required")
    given = normalized(obj.get("given", ""), where + ".given")
    # Validate Latin multiword and hyphenated names while preserving source initials.
    # Reject other conventions instead of silently producing incorrect initials.
    for word in given.split():
        for part in word.split("-"):
            if len(part) == 2 and part.endswith("."):
                part = part[0]
            if not part or not part[0].isupper() or not all("LATIN" in unicodedata.name(c, "") and c.isalpha() for c in part):
                raise ValueError(f"{where}: unsupported given-name component {part!r}")
    particles = {}
    for field in ("non-dropping-particle", "dropping-particle"):
        text = normalized(obj.get(field, ""), where + "." + field)
        if text and (not any(ch.isalpha() for ch in text) or
                     any(not ch.isalpha() and ch not in " ’'-" for ch in text)):
            raise ValueError(f"{where}.{field}: expected words, hyphens or apostrophes")
        if field in obj:
            particles[field] = text
    return Name(family, given, non_dropping=particles.get("non-dropping-particle"),
                dropping=particles.get("dropping-particle"), given_supplied="given" in obj)


@dataclass(frozen=True)
class Item:
    id: str
    names: tuple
    year: int
    title: str


def import_items(library, selection):
    if not isinstance(library, list) or not isinstance(selection, list) or not selection:
        raise ValueError("expected a CSL-JSON array and a nonempty JSON array of citation IDs")
    indexed = {}
    for obj in library:
        if not isinstance(obj, dict):
            raise ValueError("expected a CSL-JSON object")
        key = checked_id(obj.get("id"))
        if key in indexed:
            raise ValueError(f"duplicate bibliography ID {key!r}")
        indexed[key] = obj
    keys = [checked_id(k) for k in selection]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate citation ID in selection")
    items = {}
    for key in keys:
        if key not in indexed:
            raise ValueError(f"unknown citation ID {key!r}")
        obj = indexed[key]
        try:
            dates = obj["issued"]["date-parts"]
            year = dates[0][0]
        except (KeyError, TypeError, IndexError):
            raise ValueError(f"{key}: issued.date-parts must contain a year") from None
        if not isinstance(dates, list) or len(dates) != 1 or not isinstance(dates[0], list) or type(year) is not int or not 1000 <= year <= 9999:
            raise ValueError(f"{key}: one Gregorian date with a four-digit year is required")
        authors = obj.get("author", [])
        if not isinstance(authors, list):
            raise ValueError(f"{key}: author must be an array")
        names = tuple(read_name(a, f"{key}.author[{i}]") for i, a in enumerate(authors))
        items[key] = Item(key, names, year, normalized(obj.get("title", ""), f"{key}.title"))
    return items


def sort_key(item):
    return (unicodedata.normalize("NFKC", item.title).casefold(), item.id)


def suffix(index):
    letters = ""
    while index:
        index, digit = divmod(index - 1, 26)
        letters = chr(ord("a") + digit) + letters
    return letters


class Rendering:
    def __init__(self, item):
        self.item = item
        self.count = 1 if len(item.names) >= 3 else len(item.names)
        self.levels = [0] * len(item.names)
        self.suffix = ""

    def author_vector(self):
        return tuple(n.form(self.levels[i]) for i, n in enumerate(self.item.names[:self.count]))

    def comparison_vector(self):
        # Literal and personal names can print identically. Citeproc compares
        # like representations when deciding whether to expand a personal name.
        return tuple((n.literal, n.form(self.levels[i]))
                     for i, n in enumerate(self.item.names[:self.count]))

    def label(self):
        author = ", ".join(self.author_vector())
        if self.count < len(self.item.names):
            author += (", " if self.count > 1 else " ") + "et al."
        return (author + " " if author else "") + str(self.item.year) + self.suffix


def blocks(states, keys):
    grouped = defaultdict(list)
    for key in sorted(keys):
        grouped[states[key].label()].append(key)
    return [{"label": label, "ids": ids} for label, ids in sorted(grouped.items())]


def estimate(library, selection, style):
    items = import_items(library, selection)
    states = {k: Rendering(item) for k, item in items.items()}
    initial = {k: s.label() for k, s in states.items()}
    initial_blocks = [g for g in blocks(states, items) if len(g["ids"]) > 1]
    trace = []

    def change(ids, operation, fields, apply, comparison=None):
        before = blocks(states, ids)
        for k in ids:
            apply(states[k])
        after = blocks(states, ids)
        trace.append(dict(round=len(trace) + 1, operation=operation, fields=fields,
                          before=before, after=after))
        # “et al.” is a formatting marker, not a distinguishing author.
        # If one list terminates at a shared prefix, expose the first actual
        # extra author in its peer even though the visible marker differs.
        continuations = defaultdict(list)
        for k in sorted(ids):
            comparison_key = states[k].comparison_vector() if comparison is None else comparison(states[k])
            continuations[comparison_key].append(k)
        return [group for group in continuations.values() if len(group) > 1]

    if style == "editor":
        # Work inside the surviving citation block. At each author position the
        # by-cite rule tries short, initialized and full forms before moving on.
        candidates = []
        for original in initial_blocks:
            kinds = defaultdict(list)
            for k in original["ids"]:
                kinds[states[k].comparison_vector()].append(k)
            candidates.extend(group for group in kinds.values() if len(group) > 1)
        for original_ids in candidates:
            pending = [original_ids]
            last = max(len(items[k].names) for k in original_ids)
            for pos in range(last):
                next_blocks = []
                # Citeproc advances the name-list depth for the unresolved
                # siblings of this original collision together. If none can
                # split even at full detail, keep the last useful depth.
                if not any(len({tuple(n.evidence_key() for n in items[k].names) for k in ids}) > 1
                           for ids in pending):
                    break
                for ids in pending:
                    provisionals = [ids]
                    if any(states[k].count <= pos < len(items[k].names) for k in ids):
                        def reveal(s):
                            s.count = max(s.count, min(pos + 1, len(s.item.names)))
                        # The initial collision is selected by its printed label.
                        # Within it, the processor compares a newly exposed
                        # author's family component before testing given names.
                        # An attached particle can make the printed surnames
                        # different without resolving that internal comparison.
                        def revealed_family(s):
                            if pos >= len(s.item.names):
                                return None
                            name = s.item.names[pos]
                            return name.literal, name.family_for_comparison()
                        provisionals = change(ids, "add-author", [f"author[{pos}]"],
                                              reveal, revealed_family)
                    for group in provisionals:
                        if any(pos >= len(items[k].names) for k in group):
                            next_blocks.append(group)
                            continue
                        source_forms = {items[k].names[pos].evidence_key() for k in group}
                        if len(source_forms) == 1:
                            next_blocks.append(group)
                            continue
                        field = [f"author[{pos}].given", f"author[{pos}].family", f"author[{pos}].literal"]
                        for part in ("dropping-particle", "non-dropping-particle"):
                            if any(part in items[k].names[pos].source() for k in group):
                                field.append(f"author[{pos}].{part}")
                        def set_initials(s):
                            s.levels[pos] = 1
                        # By-cite compares given-name initials at this step.
                        # Differing particles may already be printed, while equal
                        # initials still call for the full given name in both rows.
                        def initial_key(s):
                            return s.item.names[pos].initials()
                        for remainder in change(group, "given-initials", field, set_initials, initial_key):
                            if len({items[k].names[pos].form(2) for k in remainder}) > 1:
                                def set_full(s):
                                    s.levels[pos] = 2
                                next_blocks.extend(change(remainder, "given-full", field, set_full))
                            else:
                                next_blocks.append(remainder)
                pending = next_blocks
                if not pending:
                    break

    for group in blocks(states, items):
        if len(group["ids"]) < 2:
            continue
        ranked = sorted(group["ids"], key=lambda k: sort_key(items[k]))
        ranks = {k: i for i, k in enumerate(ranked, 1)}
        change(ranked, "year-suffix", ["issued.date-parts[0][0]", "title", "id"],
               lambda s: setattr(s, "suffix", suffix(ranks[s.item.id])))
        trace[-1]["bibliography_order"] = ranked

    final = {k: state.label() for k, state in states.items()}
    return dict(schema="author-year-lens/1", kind="analysis", style=style, rows=report_rows(items, initial, final),
                collisions=initial_blocks, rounds=trace,
                bibliography_order=sorted(items, key=lambda k: sort_key(items[k])))


def report_rows(items, initial, final):
    rows = []
    for k, item in items.items():
        warnings = [f"author[{i}].given missing" for i, n in enumerate(item.names) if not n.literal and not n.given]
        if not item.names:
            warnings.append("author missing")
        if not item.title:
            warnings.append("title missing")
        source_names = [n.source() for n in item.names]
        rows.append(dict(id=k, initial=initial[k], final=final[k], warnings=warnings,
                         source=dict(author=source_names, year=item.year, title=item.title)))
    return rows


def decode_rendering(item, printed):
    """Match the actual label against the recorded name forms in source order.

    Punctuation can occur inside a literal or surname. Match whole candidate
    strings instead of splitting at commas. Ambiguous matches require a replay
    of actual CSL option changes, so they never produce an invented name trace.
    """
    ending = re.fullmatch(r"(.*?)(?<!\S)" + str(item.year) + r"([a-z]*)", printed)
    if ending is None:
        return None
    author = ending[1].rstrip()
    matches = []
    if not item.names and not author:
        matches.append(())
    paths = {0: ()}
    for pos, name in enumerate(item.names):
        # Prefer the least detailed level that produces each identical form.
        forms = {}
        for level in (0, 1, 2):
            forms.setdefault(name.form(level), level)
        next_paths = {}
        for offset, levels in paths.items():
            for form, level in forms.items():
                token = (", " if pos else "") + form
                if not author.startswith(token, offset):
                    continue
                end = offset + len(token)
                path = levels + (level,) if levels is not None else None
                if end in next_paths:
                    path = None
                next_paths[end] = path
        paths = next_paths
        if not paths:
            break
        remainder = ""
        if pos + 1 < len(item.names):
            remainder = (", " if pos else " ") + "et al."
        for offset, path in paths.items():
            if author[offset:] == remainder:
                matches.append(path)
    if len(matches) != 1 or matches[0] is None:
        return None
    return matches[0], ending[2]


def label_groups(values, keys):
    groups = defaultdict(list)
    for key in sorted(keys):
        groups[values[key]].append(key)
    return [{"label": label, "ids": ids} for label, ids in sorted(groups.items())]


def project_rounds(items, initial, final, bibliography):
    states = {k: Rendering(item) for k, item in items.items()}
    targets = {k: decode_rendering(item, final[k]) for k, item in items.items()}
    for k, state in states.items():
        if targets[k] is None or len(targets[k][0]) < state.count or initial[k] != state.label():
            return None
    trace = []

    def transition(keys, operation, fields, apply):
        before = blocks(states, keys)
        for k in keys:
            apply(k, states[k])
        trace.append(dict(round=len(trace) + 1, operation=operation, fields=fields,
                          before=before, after=blocks(states, keys)))

    for block in label_groups(initial, items):
        keys = block["ids"]
        if len(keys) < 2:
            continue
        last = max(len(targets[k][0]) for k in keys)
        for pos in range(last):
            shown = [k for k in keys if len(targets[k][0]) > pos]
            additional = [k for k in shown if states[k].count <= pos]
            if additional:
                def reveal(k, state):
                    state.count = pos + 1
                transition(additional, "add-author", [f"author[{pos}]"], reveal)
            for level, action in ((1, "given-initials"), (2, "given-full")):
                expanded = [k for k in shown if targets[k][0][pos] >= level]
                if not expanded:
                    continue
                fields = [f"author[{pos}].given", f"author[{pos}].family", f"author[{pos}].literal"]
                for particle in ("dropping-particle", "non-dropping-particle"):
                    if any(particle in items[k].names[pos].source() for k in expanded):
                        fields.append(f"author[{pos}].{particle}")
                def expand(k, state):
                    state.levels[pos] = level
                transition(expanded, action, fields, expand)
    for block in blocks(states, items):
        keys = [k for k in block["ids"] if targets[k][1]]
        if keys:
            def attach(k, state):
                state.suffix = targets[k][1]
            transition(keys, "year-suffix", ["issued.date-parts[0][0]", "title", "id"], attach)
            members = set(keys)
            trace[-1]["bibliography_order"] = [k for k in bibliography if k in members]
    if any(states[k].label() != final[k] for k in items):
        return None
    return trace


def processor_rounds(manuscript, initial, final):
    """If visible text has no unique field-level decomposition, rerender styles."""
    previous = initial
    rounds = []
    for stage, fields in [("names", ["author"]), ("given", ["author"]),
                          ("final", ["issued.date-parts[0][0]", "title", "id"])]:
        current = final if stage == "final" else manuscript.render(stage)
        changed = [k for k in previous if previous[k] != current[k]]
        if changed:
            rounds.append(dict(round=len(rounds) + 1, operation="csl-replay-" + stage, fields=fields,
                               before=label_groups(previous, changed), after=label_groups(current, changed)))
        previous = current
    return rounds


def analyze(library, selection, style, engine="citeproc"):
    if engine == "local":
        report = estimate(library, selection, style)
        report["processor"] = {"engine": "local", "trace": "unverified-estimate"}
        return report
    if engine != "citeproc":
        raise ValueError("unknown rendering engine")
    items = import_items(library, selection)
    order = sorted(items, key=lambda k: sort_key(items[k]))
    manuscript = Manuscript(items, order, style)
    initial = manuscript.render("initial")
    final = manuscript.render("final")
    rounds = project_rounds(items, initial, final, order)
    mode = "field-projection"
    if rounds is None:
        rounds = processor_rounds(manuscript, initial, final)
        mode = "style-replay"
    return dict(schema="author-year-lens/1", kind="analysis", style=style,
                rows=report_rows(items, initial, final),
                collisions=[g for g in label_groups(initial, items) if len(g["ids"]) > 1],
                remaining_collisions=[g for g in label_groups(final, items) if len(g["ids"]) > 1],
                rounds=rounds, bibliography_order=order, processor=manuscript.provenance(mode))


def compare(old, new, selection, style, engine="citeproc"):
    before = analyze(old, selection, style, engine)
    after = analyze(new, selection, style, engine)
    old_rows = {checked_id(r["id"]): r for r in old}
    new_rows = {checked_id(r["id"]): r for r in new}
    changes = []
    for prior, current in zip(before["rows"], after["rows"]):
        k = prior["id"]
        fields = [f for f in ("author", "issued", "title") if old_rows[k].get(f) != new_rows[k].get(f)]
        if fields or prior["final"] != current["final"]:
            changes.append(dict(id=k, edited=fields, before=prior["final"], after=current["final"],
                                label_changed=prior["final"] != current["final"]))
    return dict(schema=before["schema"], kind="comparison", style=style,
                changes=changes, before=before, after=after)


def render_text(report):
    if report["kind"] == "comparison":
        lines = ["修订影响 · " + report["style"]]
        processor = report["before"].get("processor", {})
        if processor.get("engine") == "local":
            lines.append("本地近似计算 · 未经 citeproc 核对")
        elif processor:
            lines.append(f"{processor['version']} citeproc · 修订前后均已渲染")
        for r in report["changes"]:
            reason = ", ".join(r["edited"]) or "同组条目修订"
            lines.append(f"{r['id']}  {r['before']} → {r['after']}  [{reason}]")
        return "\n".join(lines + ([] if report["changes"] else ["无相关修订或标签变化"]))
    lines = ["同引辨名室 · " + report["style"]]
    processor = report.get("processor", {})
    if processor.get("engine") == "local":
        lines.append("本地近似计算 · 未经 citeproc 核对")
    elif processor:
        explanation = "姓名字段重建" if processor["trace"] == "field-projection" else "样式开关实测"
        lines.append(f"{processor['version']} citeproc · {explanation}")
    for row in report["rows"]:
        warnings = "  [" + ", ".join(row["warnings"]) + "]" if row["warnings"] else ""
        lines.append(f"{row['id']}  {row['initial']} → {row['final']}{warnings}")
    for group in report.get("remaining_collisions", []):
        lines.append("样式渲染后仍同形 · " + group["label"] + " (" + ", ".join(group["ids"]) + ")")
    for step in report["rounds"]:
        groups = " | ".join(g["label"] + " (" + ", ".join(g["ids"]) + ")" for g in step["after"])
        prior = " | ".join(g["label"] for g in step["before"])
        lines.append(f"#{step['round']} {step['operation']}  {prior} → {groups}  [{', '.join(step['fields'])}]")
    return "\n".join(lines)


def load(path):
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f)


def write(text, output, inputs):
    if not output:
        print(text)
        return
    target = Path(output)
    if target.resolve() in {Path(p).resolve() for p in inputs}:
        raise ValueError("output would replace an input file")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(text + "\n", encoding="utf-8")
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Inspect the selected author–year citation labels.")
    commands = parser.add_subparsers(dest="cmd", required=True)
    for name in ("analyze", "compare"):
        command = commands.add_parser(name)
        command.add_argument("library")
        if name == "compare":
            command.add_argument("revision")
        command.add_argument("selection", help="JSON array of citation IDs")
        command.add_argument("--style", choices=("editor", "suffix"), default="editor")
        command.add_argument("--engine", choices=("citeproc", "local"), default="citeproc",
                             help="citeproc for verified labels (default), local for an unverified offline estimate")
        command.add_argument("--format", choices=("json", "text"), default="text")
        command.add_argument("-o", "--output")
    show = commands.add_parser("show", help="read an exported report")
    show.add_argument("report")
    args = parser.parse_args()
    try:
        if args.cmd == "show":
            report = load(args.report)
            if not isinstance(report, dict) or report.get("schema") != "author-year-lens/1" or report.get("kind") not in ("analysis", "comparison"):
                raise ValueError("unsupported report format")
            print(render_text(report))
            return
        inputs = [args.library, args.selection]
        library, selection = map(load, inputs)
        if args.cmd == "compare":
            inputs.append(args.revision)
            report = compare(library, load(args.revision), selection, args.style, args.engine)
        else:
            report = analyze(library, selection, args.style, args.engine)
        output = json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_text(report)
        write(output, args.output, inputs)
    except (ValueError, OSError, KeyError, TypeError, IndexError) as e:
        parser.exit(2, f"lens: {e}\n")


if __name__ == "__main__":
    main()
