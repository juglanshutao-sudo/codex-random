#!/usr/bin/env python3
"""Export selected Jupyter cells to Markdown, local illustrations and an audit manifest."""
import argparse
import base64
import binascii
import ctypes
import errno
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote
from xml.etree import ElementTree

FORMAT = 'commonmark+pipe_tables+strikeout+task_lists+tex_math_dollars'
TYPES = {'image/svg+xml': 'svg', 'image/png': 'png', 'image/jpeg': 'jpg',
         'image/gif': 'gif', 'image/webp': 'webp'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key {key!r}')
        result[key] = value
    return result


def multiline(value, field):
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(s, str) for s in value):
        return ''.join(value)
    raise ValueError(f'{field} must be text or a list of strings')


def cells_selected(specification, count):
    if specification is None:
        return range(1, count + 1)
    selected = set()
    for piece in specification.split(','):
        match = re.fullmatch(r'([1-9][0-9]*)(?:-([1-9][0-9]*))?', piece)
        if not match:
            raise ValueError(f'invalid --cells item {piece!r}, use e.g. 1,3-5')
        first, last = int(match[1]), int(match[2] or match[1])
        if not 1 <= first <= last <= count:
            raise ValueError(f'cell range {piece} outside 1..{count} or reversed')
        selected.update(range(first, last + 1))
    return sorted(selected)


def pandoc(source, reader, writer):
    command = ['pandoc', '--from', reader, '--to', writer, '--wrap=preserve']
    result = subprocess.run(command, input=source, capture_output=True, encoding='utf-8')
    if result.returncode:
        raise ValueError(f'Pandoc: {result.stderr.strip()}')
    return result.stdout


def decode_image(mime, value):
    text = multiline(value, mime)
    literal = mime == 'image/svg+xml' and text.lstrip('\ufeff \t\r\n').startswith('<')
    if literal:
        data = text.encode('utf-8')
    else:
        try:
            data = base64.b64decode(re.sub(r'[ \t\r\n]', '', text), validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError('invalid base64') from exc
    if mime == 'image/svg+xml':
        try:
            root = ElementTree.fromstring(data)
        except (ElementTree.ParseError, LookupError) as exc:
            raise ValueError(f'invalid SVG XML: {exc}') from exc
        valid = root.tag in ('svg', '{http://www.w3.org/2000/svg}svg')
    else:
        valid = {
            'image/png': data.startswith(b'\x89PNG\r\n\x1a\n'),
            'image/jpeg': data.startswith(b'\xff\xd8\xff'),
            'image/gif': data.startswith((b'GIF87a', b'GIF89a')),
            'image/webp': data.startswith(b'RIFF') and data[8:12] == b'WEBP',
        }[mime]
    if not valid:
        raise ValueError(f'payload signature does not match {mime}')
    return data


class HtmlImages(HTMLParser):
    """Locate only real img starts; splice the src value, preserving the rest of the tag."""
    ATTRIBUTE = re.compile(r"""\s+(?P<name>[^\s"'/>=<]+)(?:\s*=\s*(?:"(?P<double>[^"]*)"|'(?P<single>[^']*)'|(?P<bare>[^\s>]+)))?""")

    def __init__(self, source, resolve, warning):
        super().__init__()
        self.resolve = resolve
        self.warning = warning
        self.offsets = [0] + [i + 1 for i, c in enumerate(source) if c == '\n']
        self.edits = []

    def handle_starttag(self, tag, attrs):
        if tag not in ('img', 'source'):
            return
        for name, value in attrs:
            if name == 'srcset' and value and 'attachment:' in value:
                self.warning('html-srcset', value)
        if tag != 'img':
            return
        urls = [value for name, value in attrs if name == 'src']
        if not any(value and value.startswith('attachment:') for value in urls):
            return
        if len(urls) != 1:
            self.warning('html-duplicate-src', next(u for u in urls if u and u.startswith('attachment:')))
            return
        raw = self.get_starttag_text()
        # Position is relative to the original HTML fragment, even for multiline tags.
        line, column = self.getpos()
        offset = self.offsets[line - 1] + column
        pos = 4  # "<img", case independent after HTMLParser dispatch.
        while match := self.ATTRIBUTE.match(raw, pos):
            pos = match.end()
            if match['name'].lower() == 'src':
                for group in ('double', 'single', 'bare'):
                    if match[group] is not None and unescape(match[group]) == urls[0]:
                        path = self.resolve(urls[0])
                        if path is not None:
                            start, stop = match.span(group)
                            self.edits.append((offset + start, offset + stop, path))
                        return
        self.warning('html-img-attributes', urls[0])

    def rewrite(self, source):
        self.feed(source)
        self.close()
        cursor = 0
        parts = []
        for start, stop, path in self.edits:
            parts.extend((source[cursor:start], path))
            cursor = stop
        parts.append(source[cursor:])
        return ''.join(parts)


class Export:
    def __init__(self, stage, priority, marker_id):
        self.stage = stage
        self.marker_id = marker_id
        self.priority = priority
        (stage / 'images').mkdir()
        self.references = []
        self.warnings = []
        self.unused = []
        self.declarations = {}
        self.cells = []
        self.blocks = []
        self.api = None

    def media(self, row, bundle):
        """Record one occurrence, retaining provenance when decoding fails."""
        self.references.append(row)
        if bundle is None:
            row['status'] = 'missing'
            return
        row['available_mime'] = sorted(bundle)
        selected = next((mime for mime in self.priority if mime in bundle), None)
        if selected is None:
            row['status'] = 'unsupported-mime'
            return
        row['mime'] = selected
        try:
            binary = decode_image(selected, bundle[selected])
        except ValueError as exc:
            row.update(status='invalid-payload', reason=str(exc))
            return
        sha = digest(binary)
        path = 'images/' + sha + '.' + TYPES[selected]
        target = self.stage / path
        if not target.exists():
            target.write_bytes(binary)
        row.update(status='exported', sha256=sha, bytes=len(binary), path=path)

    def attachment(self, url, number, attachments, used, syntax):
        raw = url[len('attachment:'):]
        key = raw if raw in attachments else unquote(raw)
        used.add(key)
        row = dict(cell=number, origin='attachment', syntax=syntax, key=key, uri=url)
        self.media(row, attachments.get(key))
        return row.get('path')

    def transform(self, node, number, attachments, used):
        if isinstance(node, list):
            for child in node:
                self.transform(child, number, attachments, used)
        elif isinstance(node, dict):
            kind = node.get('t')
            content = node.get('c')
            if kind == 'Image':
                url = content[2][0]
                if url.startswith('attachment:'):
                    path = self.attachment(url, number, attachments, used, 'markdown')
                    if path:
                        content[2][0] = path
                # Nested image nodes inside alt text have no independently rendered source.
                return
            if kind in ('RawInline', 'RawBlock') and content[0] == 'html':
                def resolve(src):
                    return self.attachment(src, number, attachments, used, 'html-img')

                def warn(reason, uri):
                    self.warnings.append(dict(cell=number, kind=reason, uri=uri))

                content[1] = HtmlImages(content[1], resolve, warn).rewrite(content[1])
            if kind == 'Link' and content[2][0].startswith('attachment:'):
                self.warnings.append(dict(cell=number, kind='ordinary-link', uri=content[2][0]))
            self.transform(content, number, attachments, used)
            if kind is None:
                # Some Pandoc AST records are dictionaries without a node constructor.
                for value in node.values():
                    self.transform(value, number, attachments, used)

    def code(self, text, language):
        self.blocks.append({'t':'CodeBlock', 'c':[['', [language], []], text]})

    def output(self, obj, number, index):
        where = f'cell {number} output {index}'
        if not isinstance(obj, dict):
            raise ValueError(f'{where} must be an object')
        kind = obj.get('output_type')
        if kind == 'stream':
            self.code(multiline(obj.get('text'), where), 'text')
        elif kind == 'error':
            trace = obj.get('traceback')
            if not isinstance(trace, list) or not all(isinstance(s, str) for s in trace):
                raise ValueError(f'{where} traceback must be a list of strings')
            self.code('\n'.join(trace) or str(obj.get('ename', 'Error')), 'text')
        elif kind in ('display_data', 'execute_result'):
            data = obj.get('data')
            if not isinstance(data, dict):
                raise ValueError(f'{where} data must be a MIME dictionary')
            if any(mime in self.priority for mime in data):
                row = dict(cell=number, output=index, origin='output')
                self.media(row, data)
                if row['status'] == 'exported':
                    alt = [{'t':'Str','c':f'Output {number}.{index}'}]
                    self.blocks.append({'t':'Para','c':[{'t':'Image','c':[['',[],[]],alt,[row['path'],'']]}]})
                    return
            if 'text/plain' in data:
                self.code(multiline(data['text/plain'], where), 'text')
            else:
                self.warnings.append(dict(cell=number, output=index, kind='unrendered-output',
                                          available_mime=sorted(data)))
        else:
            raise ValueError(f'{where} has unknown output type {kind!r}')

    def add(self, cell, number, language):
        if not isinstance(cell, dict):
            raise ValueError(f'cell {number} must be an object')
        kind = cell.get('cell_type')
        source = multiline(cell.get('source'), f'cell {number} source')
        attachments = cell.get('attachments', {})
        if not isinstance(attachments, dict) or not all(isinstance(v, dict) for v in attachments.values()):
            raise ValueError(f'cell {number}: attachments must map names to MIME dictionaries')
        self.cells.append(dict(number=number, id=cell.get('id'), type=kind))
        self.blocks.append({'t':'RawBlock','c':['html',f'<!-- notebook cell {number} ({kind}) @{self.marker_id} -->']})
        for key in attachments:
            self.declarations.setdefault(key, []).append(number)
        used = set()
        if kind == 'markdown':
            doc = json.loads(pandoc(source, FORMAT, 'json'))
            self.api = doc['pandoc-api-version']
            self.transform(doc['blocks'], number, attachments, used)
            self.blocks.extend(doc['blocks'])
        elif kind in ('code', 'raw'):
            self.code(source, language if kind == 'code' else 'text')
            if kind == 'code':
                outputs = cell.get('outputs')
                if not isinstance(outputs, list):
                    raise ValueError(f'cell {number} outputs must be an array')
                for index, obj in enumerate(outputs, 1):
                    self.output(obj, number, index)
        else:
            raise ValueError(f'cell {number} has unknown cell_type {kind!r}')
        for key in sorted(attachments.keys() - used):
            self.unused.append(dict(cell=number, key=key, available_mime=sorted(attachments[key])))

    def finish(self, input_digest):
        if self.api is None:
            self.api = json.loads(pandoc('', FORMAT, 'json'))['pandoc-api-version']
        doc = {'pandoc-api-version': self.api, 'meta': {}, 'blocks': self.blocks}
        book = pandoc(json.dumps(doc), 'json', FORMAT)
        (self.stage / 'book.md').write_text(book, encoding='utf-8', newline='\n')
        manifest = dict(schema=2, source_sha256=input_digest, cell_marker_id=self.marker_id, mime_priority=self.priority,
                        markdown_dialect=FORMAT, cells=self.cells, references=self.references,
                        repeated_keys={k: v for k, v in sorted(self.declarations.items()) if len(v) > 1},
                        unused_attachments=self.unused, warnings=self.warnings)
        (self.stage / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)
                                                  + '\n', encoding='utf-8', newline='\n')


def publish(stage, target):
    # This operation is atomic even if another process creates an empty target directory.
    if sys.platform == 'linux':
        libc = ctypes.CDLL(None, use_errno=True)
        if not hasattr(libc, 'renameat2'):
            raise ValueError('atomic no-replace publication requires libc renameat2 on Linux')
        result = libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(target), 1)
    elif sys.platform == 'darwin':
        result = ctypes.CDLL(None, use_errno=True).renamex_np(os.fsencode(stage), os.fsencode(target), 4)
    elif os.name == 'nt':
        os.rename(stage, target)
        return
    else:
        raise ValueError('atomic no-replace publication requires Linux, macOS or Windows')
    if result != 0:
        code = ctypes.get_errno()
        if code in (errno.ENOTEMPTY, errno.EEXIST):
            raise FileExistsError(f'target already exists: {target}')
        raise OSError(code, os.strerror(code), str(target))


def run(args):
    if os.path.lexists(args.target):
        raise FileExistsError(f'target already exists: {args.target}')
    priority = args.prefer.split(',')
    if len(set(priority)) != len(priority) or any(k not in TYPES for k in priority):
        raise ValueError('--prefer requires a comma-separated, unique subset of ' + ','.join(TYPES))
    raw = args.input.read_bytes()
    nb = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_keys)
    if not isinstance(nb, dict) or type(nb.get('nbformat')) is not int or nb['nbformat'] != 4:
        raise ValueError('expected a nbformat 4 notebook')
    if not isinstance(nb.get('cells'), list) or not isinstance(nb.get('metadata'), dict):
        raise ValueError('notebook requires cells array and metadata object')
    selected = cells_selected(args.cells, len(nb['cells']))
    info = nb['metadata'].get('language_info', {})
    language = info.get('name', '') if isinstance(info, dict) else ''
    if not isinstance(language, str) or not re.fullmatch(r'[\w.+-]+', language):
        language = 'text'
    with tempfile.TemporaryDirectory(prefix='.nb-export-', dir=args.target.parent) as temp:
        stage = Path(temp) / 'package'
        stage.mkdir()
        input_digest = digest(raw)
        export = Export(stage, priority, input_digest[:16])
        for number in selected:
            export.add(nb['cells'][number - 1], number, language)
        export.finish(input_digest)
        publish(stage, args.target)
    errors = sum(row['status'] != 'exported' for row in export.references)
    print(f'{len(export.cells)} cells, {len(export.references)} image references, '
          f'{errors} unresolved, {len(export.warnings)} warnings, {len(export.unused)} unused attachments')
    return 1 if errors or export.warnings else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog='Markdown image nodes are resolved per '
        'cell, including HTML img src. Ordinary attachment links and HTML srcset need manual handling.')
    parser.add_argument('input', type=Path, help='nbformat 4 .ipynb')
    parser.add_argument('target', type=Path, help='new directory, parent must already exist')
    parser.add_argument('--cells', help='one-based positions, e.g. 1,3-5, in notebook order')
    parser.add_argument('--prefer', default=','.join(TYPES), help='ordered, comma-separated MIME list')
    try:
        return run(parser.parse_args())
    except (OSError, ValueError, RecursionError) as exc:
        print(f'export: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
