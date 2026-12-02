#!/usr/bin/env python3
"""Package the bibliography that a compiled LaTeX manuscript uses."""
import argparse
from bisect import bisect_left
from collections import defaultdict
from hashlib import sha256
import heapq
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from bibscan import FormatError, Scanner, fold


AUX_LINE = re.compile(r'^\\(citation|bibdata|bibstyle|@input)\{([^{}]*)\}')
STYLE_TOKEN = re.compile(r'%[^\n]*|"[^"\n]*"|[{}]|[^\s%"{}]+')
MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()


def read_aux(path):
    citations, databases, styles, files = [], [], [], []
    project_root = path.parent
    active = []
    visited = set()

    def read(p):
        real = p.resolve()
        if real in active:
            raise FormatError('AUX include cycle: ' + ' -> '.join(x.name for x in [*active, real]))
        if real in visited:
            return
        active.append(real)
        visited.add(real)
        files.append(p)
        for number, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            m = AUX_LINE.match(line)
            if not m:
                continue
            label, value = m.groups()
            if label == '@input':
                read(project_root / value)
            elif label == 'bibstyle':
                styles.append(value)
            elif label == 'bibdata':
                databases.extend((project_root / (v if v.endswith('.bib') else v+'.bib'))
                                 for v in value.split(',') if v)
            else:
                citations.extend({'key': k.strip(), 'source': str(p), 'line': number}
                                 for k in value.split(',') if k.strip())
        active.pop()
    read(path)
    return citations, databases, styles, files


def style_abbreviations(name, project_root, override):
    """Read declarative MACRO commands without executing a bibliography style."""
    source = override
    if source is None and name:
        filename = name if name.endswith('.bst') else name+'.bst'
        if (project_root/filename).is_file():
            source = project_root/filename
        elif re.fullmatch(r'[\w.+-]+\.bst', filename) and not filename.startswith('-') and shutil.which('kpsewhich'):
            result = subprocess.run(['kpsewhich', filename], capture_output=True, text=True)
            if result.returncode == 0 and result.stdout.strip():
                source = Path(result.stdout.strip())
    if source is None:
        return {k: None for k in MONTHS}, None
    tokens = [m[0] for m in STYLE_TOKEN.finditer(source.read_bytes().decode('latin-1'))
              if not m[0].startswith('%')]
    macros = {}
    depth = 0
    for i, token in enumerate(tokens):
        if token == '{':
            depth += 1
        elif token == '}':
            depth -= 1
        elif depth == 0 and token.lower() == 'macro':
            spec = tokens[i+1:i+7]
            if len(spec) == 6 and spec[0] == '{' and spec[2:4] == ['}', '{'] and spec[5] == '}':
                macros[fold(spec[1])] = spec[4].strip('"')
    return macros, source


class Closure:
    def __init__(self, records, style):
        self.records = records
        self.style = style
        self.entries = {}
        self.defs = defaultdict(list)
        self.keep = set()
        self.reasons = defaultdict(list)
        self.parent = {}
        self.uses = defaultdict(set)
        self.styles_used = set()
        self.warnings = []
        self.values = {}
        self.scanned_definitions = set()
        for i, r in enumerate(records):
            key = fold(r.name)
            if r.kind == 'string':
                self.defs[key].append(i)
            elif r.kind != 'preamble':
                if key in self.entries:
                    first = self.records[self.entries[key]]
                    raise FormatError(f'{r.where}: duplicate key {r.name!r}, first at {first.where}')
                self.entries[key] = i

    def retain(self, i, reason):
        if reason not in self.reasons[i]:
            self.reasons[i].append(reason)
        self.keep.add(i)

    def binding(self, part, i):
        key = fold(part.value)
        record = self.records[i]
        if record.kind == 'string' and fold(record.name) == key:
            raise FormatError(f'{record.where}: string cycle: {record.name} refers to itself')
        definitions = self.defs[key]
        pos = bisect_left(definitions, i)
        self.uses[key].add(i)
        if pos:
            definition = definitions[pos-1]
            self.retain(definition, f'string used by {record.name or "@preamble"}')
            return definition
        if key in self.style:
            self.styles_used.add(key)
            return None
        forward = ' (definition occurs later)' if definitions else ''
        raise FormatError(f'{record.where}: undefined string {part.value!r}{forward}')

    def evaluate(self, parts, i, need_value=False):
        # A definition may itself use older definitions. Inspect each once even
        # for deep chains. Only crossref keys require actual materialization.
        stack = [(parts, i)]
        needed = set()
        while stack:
            expr, owner = stack.pop()
            for part in expr:
                if not part.macro:
                    continue
                definition = self.binding(part, owner)
                if definition is None:
                    continue
                if need_value:
                    if definition in self.values or definition in needed:
                        continue
                    needed.add(definition)
                elif definition in self.scanned_definitions:
                    continue
                self.scanned_definitions.add(definition)
                stack.append((self.records[definition].fields['value'], definition))

        if not need_value:
            return ''

        def expand(expr, owner):
            result = []
            for part in expr:
                value = part.value
                if part.macro:
                    definition = self.binding(part, owner)
                    value = self.style[fold(part.value)] if definition is None else self.values[definition]
                    if value is None:
                        raise FormatError(f'{self.records[owner].where}: supply --bst to expand {part.value!r}')
                result.append(value)
            return ''.join(result)

        for definition in sorted(needed):
            self.values[definition] = expand(self.records[definition].fields['value'], definition)
        return expand(parts, i)

    def select(self, citations):
        if not citations:
            raise FormatError('AUX contains no citation commands; run LaTeX on the manuscript first')
        roots = []
        spellings = {}
        for citation in citations:
            key = citation['key']
            if key == '*':
                roots.extend(self.entries.values())
                for i in self.entries.values():
                    self.retain(i, 'wildcard')
                continue
            lower = fold(key)
            if lower in spellings and spellings[lower] != key:
                raise FormatError(f'AUX uses conflicting capitalization: {spellings[lower]!r}, {key!r}')
            spellings[lower] = key
            if lower not in self.entries:
                raise FormatError(f'{citation["source"]}:{citation["line"]}: missing cited entry {key!r}')
            i = self.entries[lower]
            self.retain(i, 'cited')
            roots.append(i)
        complete = set()
        for i in roots:
            path = []
            positions = {}
            while i not in complete:
                if i in positions:
                    cycle = [*path[positions[i]:], i]
                    raise FormatError('crossref cycle: ' + ' -> '.join(self.records[n].name for n in cycle))
                path.append(i)
                positions[i] = len(path)-1
                r = self.records[i]
                for field, parts in r.fields.items():
                    if field != 'crossref':
                        self.evaluate(parts, i)
                if 'crossref' not in r.fields:
                    break
                target = self.evaluate(r.fields['crossref'], i, True).strip()
                key = fold(target)
                if key not in self.entries:
                    raise FormatError(f'{r.where}: {r.name!r} has missing crossref parent {target!r}')
                parent = self.entries[key]
                self.retain(parent, f'crossref from {r.name}')
                self.parent[i] = parent
                i = parent
            complete.update(path)
        for i, r in enumerate(self.records):
            if r.kind == 'preamble':
                self.retain(i, 'global preamble')
                self.evaluate(r.fields['value'], i)
        for child, parent in self.parent.items():
            if parent in self.parent:
                self.warnings.append(f'nested crossref from {self.records[child].name}; '
                                     'classic BibTeX may not inherit all grandparent fields')
            if child > parent:
                self.warnings.append(f'moved parent {self.records[parent].name} after {self.records[child].name}')

    def output_order(self):
        # Stable topological order: retain original ordering unless dependencies require a move.
        edges = {i: set() for i in self.keep}
        pending = dict.fromkeys(self.keep, 0)
        def precede(a, b):
            if b not in edges[a]:
                edges[a].add(b)
                pending[b] += 1
        for child, parent in self.parent.items():
            precede(child, parent)
        preambles = sorted(i for i in self.keep if self.records[i].kind == 'preamble')
        for a,b in zip(preambles, preambles[1:]):
            precede(a,b)
        for key, consumers in self.uses.items():
            versions = [i for i in self.defs[key] if i in self.keep]
            for a,b in zip(versions, versions[1:]):
                precede(a,b)
            for i in consumers:
                pos = bisect_left(versions, i)
                if pos:
                    precede(versions[pos-1], i)
                if pos < len(versions) and versions[pos] != i:
                    precede(i, versions[pos])
        ready = [i for i in self.keep if pending[i] == 0]
        heapq.heapify(ready)
        order = []
        while ready:
            i = heapq.heappop(ready)
            order.append(i)
            for target in edges[i]:
                pending[target] -= 1
                if not pending[target]:
                    heapq.heappush(ready, target)
        if len(order) != len(self.keep):
            raise FormatError('cannot order parents after children while preserving string redefinitions; '
                              'repair the source order')
        return order


def run(args):
    out = args.output
    if os.path.lexists(out):
        raise FormatError(f'output already exists: {out}; choose a new directory')
    citations, sources, styles, auxfiles = read_aux(args.aux)
    sources = args.bib or sources
    if not sources:
        raise FormatError('no databases in AUX; supply --bib FILE ...')
    if len(set(styles)) > 1:
        raise FormatError('multiple bibliography styles; select one bibliography job')
    style, style_path = style_abbreviations(styles[0] if styles else '', args.aux.resolve().parent, args.bst)
    records = [r for src in sources for r in Scanner(src).records()]
    closure = Closure(records, style)
    closure.select(citations)
    order = closure.output_order()
    exported = b'\n\n'.join(records[i].raw for i in order)
    if exported:
        exported += b'\n'
    manifest = {
        'schema': 1, 'citations': citations, 'aux_files': [str(x) for x in auxfiles],
        'databases': [str(x) for x in sources],
        'style': {'name': styles[0] if styles else None, 'path': str(style_path) if style_path else None,
                  'abbreviations_used': sorted(closure.styles_used)},
        'records': [], 'warnings': closure.warnings, 'output_sha256': sha256(exported).hexdigest()
    }
    for i in order:
        r = records[i]
        manifest['records'].append({'kind': r.kind, 'key': r.name, 'source': str(r.path), 'line': r.line,
                                    'bytes': [r.start,r.end], 'sha256': sha256(r.raw).hexdigest(),
                                    'retained_for': closure.reasons[i]})
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='.bib-portage-') as temp:
        stage = Path(temp)/'bundle'
        stage.mkdir()
        (stage/'references.bib').write_bytes(exported)
        (stage/'sources.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        if os.path.lexists(out):
            raise FormatError(f'output already exists: {out}')
        stage.rename(out)
    for warning in closure.warnings:
        print('warning:', warning, file=sys.stderr)
    print(f'{out}/references.bib: {len(order)} of {len(records)} records; provenance in sources.json')


def main():
    if sys.argv[1:2] in (['verify'], ['restore']):
        from bibaudit import main as audit_main
        raise SystemExit(audit_main(sys.argv[1], sys.argv[2:]))
    cli = argparse.ArgumentParser(description=__doc__, epilog='For a saved package use verify --help or restore --help.')
    cli.add_argument('aux', type=Path, help='top-level LaTeX .aux file')
    cli.add_argument('-o','--output', type=Path, required=True, help='new directory for references.bib and sources.json')
    cli.add_argument('--bib', type=Path, nargs='+', help='override AUX database paths in BibTeX processing order')
    cli.add_argument('--bst', type=Path, help='bibliography style to use for external abbreviations')
    try:
        run(cli.parse_args())
    except (OSError, UnicodeError, FormatError) as error:
        cli.exit(2, f'bib-portage: {error}\n')


if __name__ == '__main__':
    main()
