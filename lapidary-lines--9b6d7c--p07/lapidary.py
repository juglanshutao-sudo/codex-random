#!/usr/bin/env python3
"""Line-by-line EpiDoc proof sheets. Python 3.10+, standard library."""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from xml.parsers import expat

TEI = 'http://www.tei-c.org/ns/1.0'
XML_ID = 'http://www.w3.org/XML/1998/namespace}id'
MAX_BYTES = 8 * 1024 * 1024


class InputError(ValueError):
    pass


@dataclass
class Node:
    tag: str
    attrs: dict
    line: int
    path: str
    parts: list = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)


def read_xml(path):
    with Path(path).open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise InputError('input exceeds 8 MiB')
    parser = expat.ParserCreate(namespace_separator='}')
    stack = []
    root = None

    def start(name, attrs):
        nonlocal root
        if len(stack) > 100:
            raise InputError(f'XML line {parser.CurrentLineNumber}: nesting exceeds 100')
        ns, _, local = name.rpartition('}')
        tag = local if ns == TEI else f'{{{ns}}}{local}'
        index = 1
        prefix = ''
        if stack:
            parent = stack[-1]
            parent.counts[tag] += 1
            index = parent.counts[tag]
            prefix = parent.path
        node = Node(tag, attrs, parser.CurrentLineNumber, f'{prefix}/{tag}[{index}]')
        if stack:
            stack[-1].parts.append(node)
        else:
            root = node
        stack.append(node)

    def doctype(*_):
        raise InputError(f'XML line {parser.CurrentLineNumber}: DTD is outside the supported profile')

    parser.StartElementHandler = start
    parser.EndElementHandler = lambda _: stack.pop()
    parser.CharacterDataHandler = lambda s: stack[-1].parts.append(s) if stack else None
    parser.StartDoctypeDeclHandler = doctype
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise InputError(str(exc)) from exc
    if root.tag != 'TEI':
        raise InputError('root must be TEI in http://www.tei-c.org/ns/1.0')
    return root


def children(node):
    return (part for part in node.parts if isinstance(part, Node))


def edition_nodes(root):
    def descend(node):
        if node.tag == 'div' and node.attrs.get('type') == 'edition':
            yield node
        elif node.tag in ('body', 'div'):
            for child in children(node):
                yield from descend(child)
    return [edition for text in children(root) if text.tag == 'text'
            for body in children(text) if body.tag == 'body' for edition in descend(body)]


@dataclass(frozen=True)
class State:
    supplied: str = ''
    expansion: bool = False
    trace: bool = False
    mode: str = 'both'
    sources: tuple = ()


@dataclass
class Row:
    part: str
    label: str
    origin: Node
    atoms: list = field(default_factory=list)
    marks: dict = field(default_factory=dict)


def compact(text):
    return re.sub(r'[\t\r\n ]+', ' ', text)


def dotted(text):
    result = []
    for char in unicodedata.normalize('NFD', text):
        if char.isalpha():
            result.append([char])
        elif unicodedata.combining(char) and result:
            result[-1].append(char)
        else:
            result.append([char])
    for cluster in result:
        if cluster[0].isalpha() and '\u0323' not in cluster:
            cluster.append('\u0323')
    return ''.join(unicodedata.normalize('NFD', ''.join(cluster)) for cluster in result)


def gap_label(node):
    a = node.attrs
    if any(isinstance(p, Node) or p.strip() for p in node.parts):
        raise InputError('nonempty gap requires interpretation')
    if a.get('reason') not in ('lost', 'illegible'):
        raise InputError('gap requires reason="lost" or "illegible"')
    size = a.get('quantity')
    extent = a.get('extent')
    lower, upper = a.get('atLeast'), a.get('atMost')
    def positive(value):
        return bool(re.fullmatch(r'[1-9][0-9]{0,8}', value or ''))
    if size and positive(size) and not any((extent, lower, upper)):
        amount = size
    elif extent == 'unknown' and not any((size, lower, upper)):
        amount = '?'
    elif positive(lower) and positive(upper) and int(lower) <= int(upper) and not any((size, extent)):
        amount = f'{lower}–{upper}'
    else:
        raise InputError('gap needs one positive quantity, extent="unknown", or ordered atLeast/atMost')
    unit = a.get('unit')
    if unit not in ('character', 'line'):
        raise InputError('gap unit must be character or line')
    if a.get('precision', 'high') not in ('high', 'low'):
        raise InputError('gap precision must be high or low')
    if a.get('precision') == 'low':
        amount = '≈' + amount
    name = 'char' if unit == 'character' else 'line'
    kind = 'lost' if a['reason'] == 'lost' else 'illeg.'
    cert = a.get('cert', 'high')
    if cert not in ('high', 'medium', 'low', 'unknown'):
        raise InputError('unrecognized gap certainty')
    annotation = '' if cert == 'high' else f' | cert={cert}'
    return f'⟨{kind} {amount} {name}{annotation}⟩'


class Proof:
    def __init__(self, edition):
        self.rows = []
        self.diagnostics = []
        self.part = (edition.attrs.get('n') or edition.attrs.get(XML_ID)
                     or edition.attrs.get('subtype') or 'edition')
        self.origin = edition
        self.row = None
        self.walk_parts(edition, State())
        if not self.rows:
            raise InputError(f'XML line {edition.line} {edition.path}: edition has no transcribed lines')

    def ensure_row(self, origin=None, label='·'):
        if self.row is None:
            self.row = Row(self.part, label, origin or self.origin)
            self.rows.append(self.row)
        return self.row

    def emit(self, text, state):
        if not text or (self.row is None and not text.strip()):
            return
        row = self.ensure_row()
        row.atoms.append((compact(text), state))
        for source in state.sources:
            row.marks.setdefault(source.path, (source, []))[1].append(text)

    def walk_parts(self, node, state):
        for item in node.parts:
            if isinstance(item, str):
                self.emit(item, state)
            else:
                self.walk(item, state)

    def mark(self, node, state):
        return replace(state, sources=state.sources + (node,))

    def unsupported(self, node, state, reason):
        row = self.ensure_row()
        marked = self.mark(node, state)
        self.diagnostics.append((len(self.rows), row.part, row.label,
                                 node.line, node.path, reason))
        self.emit('⟪review⟫', marked)
        for kind, boundary in withheld_boundaries(node):
            if kind == 'ambiguous':
                self.new_row(boundary, '?')
                self.diagnostics.append((len(self.rows), self.part, '?', boundary.line,
                                         boundary.path, 'branch has line breaks; subsequent line is uncertain'))
            else:
                self.new_row(boundary, boundary.attrs.get('n', '·'))
            self.emit('⟪review⟫', marked)

    def new_row(self, node, label):
        self.row = None
        self.ensure_row(node, label)

    def walk(self, node, state):
        tag = node.tag
        if tag == 'lb':
            self.new_row(node, node.attrs.get('n', '·'))
        elif tag == 'ab' or (tag == 'div' and node.attrs.get('type') == 'textpart'):
            old_part, old_origin = self.part, self.origin
            self.row = None
            if tag == 'div':
                label = node.attrs.get('n') or node.attrs.get(XML_ID) or node.path.rsplit('/', 1)[-1]
                self.part += '/' + label
            self.origin = node
            self.walk_parts(node, state)
            self.part, self.origin, self.row = old_part, old_origin, None
        elif tag == 'gap':
            try:
                label = gap_label(node)
            except InputError as exc:
                self.unsupported(node, state, str(exc))
            else:
                self.emit(label, self.mark(node, state))
        elif tag == 'supplied':
            cert = node.attrs.get('cert', 'high')
            if node.attrs.get('reason') != 'lost' or cert not in ('low', 'medium', 'high', 'unknown'):
                self.unsupported(node, state, 'unsupported supplied reason or certainty')
            else:
                self.walk_parts(node, replace(self.mark(node, state), supplied=cert))
        elif tag in ('unclear', 'ex'):
            prop = {'trace': True} if tag == 'unclear' else {'expansion': True}
            self.walk_parts(node, replace(self.mark(node, state), **prop))
        elif tag == 'g':
            if all(isinstance(p, str) for p in node.parts) and ''.join(node.parts).strip():
                self.walk_parts(node, self.mark(node, state))
            else:
                self.unsupported(node, state, 'glyph has no plain literal transcription')
        elif tag in ('w', 'name', 'persName', 'placeName', 'roleName', 'num', 'seg', 'foreign', 'expan', 'abbr'):
            self.walk_parts(node, state)
        elif tag == 'choice':
            parts = list(children(node))
            if (sorted(ch.tag for ch in parts) != ['abbr', 'expan'] or
                    any(isinstance(p, str) and p.strip() for p in node.parts) or
                    any(contains_lb(ch) for ch in parts)):
                self.unsupported(node, state, 'choice needs one inline abbr and expan')
            else:
                for child in parts:
                    mode = 'surface' if child.tag == 'abbr' else 'editor'
                    self.walk_parts(child, replace(self.mark(child, state), mode=mode))
        else:
            self.unsupported(node, state, f'unsupported element {tag}, subtree withheld')


def withheld_boundaries(node):
    """Keep physical milestones in an opaque span without choosing a reading."""
    if node.tag in ('note', 'desc'):
        return  # A break in editorial prose does not locate inscribed letters.
    if node.tag in ('app', 'choice', 'subst'):
        if contains_lb(node):
            yield 'ambiguous', node
        return
    if node.tag == 'lb':
        yield 'line', node
        return
    for child in children(node):
        yield from withheld_boundaries(child)


def contains_lb(node):
    return node.tag == 'lb' or any(contains_lb(child) for child in children(node))


def render(row, mode):
    runs = []
    # Coalesce character-data callbacks before styling. XML entities or parser
    # buffers may split a single <ex> or an existing combining sequence.
    visible = []
    for text, state in row.atoms:
        if state.mode not in ('both', mode) or (mode == 'surface' and state.expansion):
            continue
        key = state.supplied, state.expansion, state.trace
        if visible and visible[-1][0] == key:
            visible[-1][1].append(text)
        else:
            visible.append((key, [text]))
    for (style, expansion, trace), pieces in visible:
        text = ''.join(pieces)
        if trace:
            text = dotted(text)
        if expansion:
            text = '(' + text + ')'
        if runs and runs[-1][0] == style:
            runs[-1][1] += text
        else:
            runs.append([style, text])
    # A space between sibling restorations belongs inside their shared brackets.
    joined = []
    for style, text in runs:
        if (style and len(joined) >= 2 and joined[-2][0] == style
                and not joined[-1][0] and not joined[-1][1].strip()):
            _, space = joined.pop()
            joined[-1][1] += space + text
        else:
            joined.append([style, text])
    out = []
    for style, text in joined:
        if not style:
            out.append(text)
        elif mode == 'surface':
            out.append('◇')
        else:
            suffix = '' if style == 'high' else f'(?{"" if style == "low" else " " + style})'
            out.append('[' + text + suffix + ']')
    return compact(''.join(out)).strip()


def tsv(header, rows):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue()


def width(text):
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in 'WF'
               else 1 for c in text)


def padded_table(rows):
    widths = [max(width(r[i]) for r in rows) for i in range(len(rows[0]) - 1)]
    return '\n'.join('  '.join([t + ' ' * (w - width(t)) for t, w in zip(r, widths)] + [r[-1]])
                     for r in rows) + '\n'


def outputs(proof):
    pairs = [('ROW', 'PART', 'LINE', 'SURFACE', 'EDITOR')]
    marks, origins = [], []
    for index, row in enumerate(proof.rows, 1):
        pairs.append((str(index), row.part, row.label, render(row, 'surface') or '∅',
                      render(row, 'editor') or '∅'))
        origins.append((index, row.part, row.label, row.origin.line, row.origin.path))
        for node, texts in row.marks.values():
            attrs = {k.replace('http://www.w3.org/XML/1998/namespace}', 'xml:'): v
                     for k, v in node.attrs.items()}
            marks.append((index, row.part, row.label, node.tag, compact(''.join(texts)).strip(),
                          json.dumps(attrs, ensure_ascii=False, sort_keys=True), node.line, node.path))
    return {
        'proof.txt': padded_table(pairs),
        'marks.tsv': tsv(('row', 'part', 'line', 'element', 'content', 'attributes', 'xml_line', 'path'), marks),
        'lines.tsv': tsv(('row', 'part', 'line', 'xml_line', 'path'), origins),
        'diagnostics.tsv': tsv(('row', 'part', 'line', 'xml_line', 'path', 'message'), proof.diagnostics),
    }


def publish(dest, files):
    if dest.exists():
        raise InputError(f'output already exists: {dest}')
    # Build and validate as a unit before making the bundle visible.
    with tempfile.TemporaryDirectory(dir=dest.parent) as staging:
        bundle = Path(staging) / 'bundle'
        bundle.mkdir()
        for name, data in files.items():
            path = bundle / name
            path.write_text(data, encoding='utf-8')
            if path.read_text(encoding='utf-8') != data:
                raise OSError(f'could not verify {name}')
        os.rename(bundle, dest)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('xml', help='UTF-8 or XML-declared input encoding')
    ap.add_argument('--out', type=Path, help='new bundle directory')
    select = ap.add_mutually_exclusive_group()
    select.add_argument('--edition', help='select div type="edition" by xml:id')
    select.add_argument('--edition-number', type=int, help='select edition by its listed number')
    select.add_argument('--list-editions', action='store_true', help='list edition addresses and responsible editors')
    args = ap.parse_args(argv)
    if args.list_editions and args.out:
        ap.error('--list-editions writes to standard output')
    if not args.list_editions and not args.out:
        ap.error('--out is required for a proof sheet')
    try:
        editions = edition_nodes(read_xml(args.xml))
        if not editions:
            raise InputError('no edition found in TEI/text/body')
        if args.list_editions:
            rows = [(i, n.attrs.get(XML_ID, ''), n.attrs.get('subtype', ''),
                     n.attrs.get('http://www.w3.org/XML/1998/namespace}lang', ''),
                     n.attrs.get('resp', ''), n.line, n.path)
                    for i, n in enumerate(editions, 1)]
            sys.stdout.write(tsv(('number','xml_id','subtype','xml_lang','resp','xml_line','path'), rows))
            return 0
        if args.edition:
            editions = [n for n in editions if n.attrs.get(XML_ID) == args.edition]
        if args.edition_number is not None:
            if not 1 <= args.edition_number <= len(editions):
                raise InputError(f'edition number must be in 1..{len(editions)}')
            editions = [editions[args.edition_number - 1]]
        if len(editions) != 1:
            raise InputError(f'found {len(editions)} matching editions; inspect --list-editions '
                             'and select --edition-number N or --edition ID')
        proof = Proof(editions[0])
        files = outputs(proof)
        publish(args.out, files)
        sys.stdout.write(files['proof.txt'])
        if proof.diagnostics:
            print(f'{len(proof.diagnostics)} issue(s): see diagnostics.tsv', file=sys.stderr)
            return 1
        return 0
    except (OSError, InputError) as exc:
        print(f'lapidary: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
