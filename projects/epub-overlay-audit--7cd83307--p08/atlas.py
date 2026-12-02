"""Readalong Atlas: offline, spine-ordered EPUB 3 overlay editor's report."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from email.message import Message
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

from media_extent import inspect_audio

OPF = '{http://www.idpf.org/2007/opf}'
OCF = '{urn:oasis:names:tc:opendocument:xmlns:container}'
HTML = '{http://www.w3.org/1999/xhtml}'
SMIL = '{http://www.w3.org/ns/SMIL}'
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
SKIP = {'script', 'style', 'template', 'noscript', 'audio', 'video', 'rt', 'rp'}

# Default XHTML display boundaries used only for the human-readable transcript.
BLOCKS = set(('address article aside blockquote caption dd details div dl dt fieldset figcaption figure '
              'footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol p pre section summary table '
              'tbody td th thead tr ul').split())


def audio_format(media_type):
    header = Message()
    header['Content-Type'] = media_type
    kind = header.get_content_type()
    if kind in {'audio/mpeg', 'audio/mp4'}:
        return kind
    codecs = header.get_param('codecs', '')
    if kind == 'audio/ogg' and codecs.strip().lower() == 'opus':
        return 'audio/ogg; codecs=opus'
    return None


def clock(value):
    """Return exact decimal seconds for a restricted SMIL clock."""
    if re.fullmatch(r'(?:[0-9]+:)?[0-5][0-9]:[0-5][0-9](?:\.[0-9]+)?', value):
        result = Decimal(0)
        for part in value.split(':'):
            result = result * 60 + Decimal(part)
        return result
    match = re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)(h|min|s|ms)?', value)
    if not match:
        raise ValueError(f'invalid clock {value!r}')
    return Decimal(match[1]) * {None: 1, 's': 1, 'ms': Decimal('.001'), 'min': 60, 'h': 3600}[match[2]]


def seconds(value):
    return None if value is None else format(value, 'f')


def resolve(base, uri):
    parts = urlsplit(uri)
    if not uri or parts.scheme or parts.netloc or parts.query or re.search(r'%(?![0-9a-fA-F]{2})', uri):
        raise ValueError(f'expected a local EPUB reference, got {uri!r}')
    path = unquote(parts.path, errors='strict')
    if path.startswith('/') or '\\' in path:
        raise ValueError(f'invalid EPUB path {uri!r}')
    path = posixpath.normpath(posixpath.join(posixpath.dirname(base), path)) if path else base
    if path == '..' or path.startswith('../'):
        raise ValueError(f'reference above EPUB root {uri!r}')
    return path, unquote(parts.fragment, errors='strict')


def xml(book, path):
    try:
        return ET.fromstring(book.read(path))
    except (KeyError, ET.ParseError) as exc:
        raise ValueError(f'{path}: {exc}') from exc


def compact(text):
    return ' '.join(text.split())


class Document:
    """A run is a nonblank text node, child tail or nonblank image alternative."""
    def __init__(self, root):
        body = root.find(HTML + 'body')
        if root.tag != HTML + 'html' or body is None:
            raise ValueError('expected XHTML with a body')
        self.ids = defaultdict(list)
        self.runs = []
        self.owners = []
        self.recordings = []
        self.display = []
        self.space = ''
        self.body = self.walk(root, '/html[1]', True)

    def walk(self, element, path, visible):
        name = element.tag.split('}')[-1]
        hidden = ('hidden' in element.attrib or element.get('aria-hidden', '').lower() == 'true'
                  or name in SKIP or element.tag == HTML + 'head')
        visible = visible and not hidden
        boundary = visible and element.tag.startswith(HTML) and name in BLOCKS
        if boundary:
            self.space = ' '
        start = len(self.runs)

        def append(text, location):
            if visible and text:
                if not text.strip():
                    self.space = ' '
                    return
                self.display.append(self.space + text)
                self.space = ''
                self.runs.append({'index': len(self.runs), 'dom': location, 'text': text})
                self.owners.append([])
                self.recordings.append([])

        append(element.text, path + '/text()[1]')
        if element.tag == HTML + 'img':
            append(element.get('alt'), path + '/@alt')
        counts = Counter()
        if visible and name == 'br':
            self.space = ' '
        for child in element:
            tag = child.tag.split('}')[-1]
            counts[tag] += 1
            child_path = f'{path}/{tag}[{counts[tag]}]'
            self.walk(child, child_path, visible)
            append(child.tail, child_path + '/following-sibling::text()[1]')
        if boundary:
            self.space = ' '
        target = (start, len(self.runs), path)
        for ident in {element.get('id'), element.get(XML_ID)} - {None}:
            self.ids[ident].append(target)
        return target


def audit(book, probe=None):
    names = set(book.namelist())
    if len(names) != len(book.namelist()):
        raise ValueError('duplicate ZIP member name')
    rootfile = xml(book, 'META-INF/container.xml').find('.//' + OCF + 'rootfile')
    if rootfile is None or not rootfile.get('full-path'):
        raise ValueError('no package rootfile')
    package, _ = resolve('', rootfile.get('full-path'))
    opf = xml(book, package)
    manifest = {}
    resources = defaultdict(list)
    for item in opf.findall(f'{OPF}manifest/{OPF}item'):
        ident = item.get('id')
        if not ident or ident in manifest:
            raise ValueError(f'missing or duplicate manifest ID {ident!r}')
        href = item.get('href', '')
        manifest[ident] = (item, href)
        try:
            member, fragment = resolve(package, href)
        except ValueError:
            continue  # Remote resources are outside the local audio lookup.
        if not fragment:
            resources[member].append(item.get('media-type', ''))
    spine = opf.find(OPF + 'spine')
    if spine is None or not list(spine):
        raise ValueError('empty or missing spine')
    durations = {m.get('refines', '').lstrip('#'): (m.text or '').strip()
                 for m in opf.findall(f'{OPF}metadata/{OPF}meta') if m.get('property') == 'media:duration'}
    result = {'schema': 'readalong-atlas/1', 'package': package, 'chapters': [], 'diagnostics': []}
    measured = {}
    if probe:
        result['audio_measurements'] = measured
    last_audio = {}
    known_total = Decimal(0)
    total_known = True

    def issue(level, code, where, detail, **extra):
        result['diagnostics'].append(dict(severity=level, code=code, location=where, detail=detail, **extra))

    def check_duration(key, computed, where):
        if key in durations:
            try:
                declared = clock(durations[key])
                if computed is not None and abs(computed - declared) > Decimal('.001'):
                    issue('warning', 'duration-mismatch', where, 'Compare package duration with the clip sum.',
                          declared_s=seconds(declared), computed_s=seconds(computed))
            except ValueError as exc:
                issue('error', 'invalid-declared-duration', where, str(exc))

    for ordinal, itemref in enumerate(spine.findall(OPF + 'itemref'), 1):
        ident = itemref.get('idref')
        chapter = dict(spine=ordinal, idref=ident, linear=itemref.get('linear', 'yes'), passages=[], runs=[])
        result['chapters'].append(chapter)
        if ident not in manifest:
            issue('error', 'missing-spine-item', f'spine[{ordinal}]', f'Unknown idref {ident!r}')
            total_known = False
            continue
        source, href = manifest[ident]
        try:
            docpath, _ = resolve(package, href)
            chapter['document'] = docpath
            doc = Document(xml(book, docpath))
        except ValueError as exc:
            issue('error', 'unreadable-document', href, str(exc))
            total_known = False
            continue
        for duplicate, targets in doc.ids.items():
            if len(targets) > 1:
                issue('error', 'duplicate-id', docpath, duplicate, dom=[t[2] for t in targets])
        overlay_id = source.get('media-overlay')
        smil = None
        if overlay_id:
            try:
                if overlay_id not in manifest:
                    raise ValueError(f'Unknown media-overlay {overlay_id!r}')
                overlay, _ = resolve(package, manifest[overlay_id][1])
                chapter['overlay'] = overlay
                smil = xml(book, overlay)
                if smil.tag != SMIL + 'smil' or smil.find(SMIL + 'body') is None:
                    raise ValueError('expected SMIL with a body')
            except ValueError as exc:
                smil = None
                issue('error', 'unreadable-overlay', docpath, str(exc))
        else:
            issue('info', 'no-overlay', docpath, 'Spine item has no linked media overlay.')
        last_start = -1
        known = Decimal(0)
        duration_known = smil is not None or not overlay_id
        pars = [] if smil is None else list(smil.find(SMIL + 'body').iter(SMIL + 'par'))
        for number, par in enumerate(pars, 1):
            ref = f'{overlay}:par[{number}]'
            row = dict(par=number, id=par.get('id'), location=ref)
            chapter['passages'].append(row)
            text = par.find(SMIL + 'text')
            audio = par.find(SMIL + 'audio')
            target = None
            raw = '' if text is None else text.get('src', '')
            row['text_src'] = raw
            try:
                dest, anchor = resolve(overlay, raw)
                if dest != docpath:
                    raise ValueError(f'Expected {docpath}, got {dest}')
                targets = doc.ids.get(anchor, []) if anchor else [doc.body]
                if len(targets) != 1:
                    raise ValueError(f'Fragment {anchor!r} resolves to {len(targets)} elements')
                target = targets[0]
            except ValueError as exc:
                issue('error', 'unresolved-target', ref, str(exc), src=raw)
            if target is not None:
                start, end, dom = target
                row.update(dom=dom, run_range=[start, end],
                           phrase=compact(''.join(doc.display[start:end])))
                if start == end:
                    issue('info', 'no-readable-text', ref, 'Target has no eligible text.', dom=dom)
                else:
                    if start < last_start:
                        issue('warning', 'reading-order', ref, 'Target precedes the preceding passage in the XHTML.',
                              previous_start=last_start, current_start=start)
                    last_start = start
                    overlap = [i for i in range(start, end) if doc.owners[i]]
                    if overlap:
                        issue('warning', 'repeated-text', ref, 'Text also occurs in an earlier passage.',
                              runs=overlap, earlier_pars=sorted({p for i in overlap for p in doc.owners[i]}))
                    for i in range(start, end):
                        doc.owners[i].append(number)
            row['playback'] = 'tts' if audio is None else 'recording'
            length = None
            if audio is not None:
                audio_uri = audio.get('src', '')
                row.update(audio_src=audio_uri, clip_begin=audio.get('clipBegin'), clip_end=audio.get('clipEnd'))
                try:
                    asset, fragment = resolve(overlay, audio_uri)
                    row['asset'] = asset
                    if fragment or asset not in names:
                        raise ValueError(f'Expected a local audio member: {audio_uri!r}')
                    types = resources.get(asset, [])
                    if len(types) != 1:
                        raise ValueError(f'Expected one manifest item for {asset}, found {len(types)}')
                    row['media_type'] = types[0]
                    format_name = audio_format(types[0])
                    if format_name is None:
                        raise ValueError(f'Unsupported audio media type {types[0]!r} for {asset}')
                    begin = clock(audio.get('clipBegin', '0'))
                    end_time = clock(audio.get('clipEnd')) if audio.get('clipEnd') is not None else None
                    if end_time is not None and end_time <= begin:
                        raise ValueError('Clip end must follow clip begin')
                    if probe:
                        if asset not in measured:
                            try:
                                measured[asset] = inspect_audio(book, asset, format_name, probe)
                            except ValueError as exc:
                                measured[asset] = {'error': str(exc)}
                        measurement = measured[asset]
                        if 'error' in measurement:
                            raise ValueError(measurement['error'])
                        extent = Decimal(measurement['duration_s'])
                        # Millisecond-rounded endpoints can be slightly past the final sample.
                        if begin >= extent or (end_time is not None and end_time > extent + Decimal('.001')):
                            raise ValueError(f'Clip outside measured audio extent {extent} s')
                        if end_time is None:
                            end_time = extent
                            row['end_source'] = 'measured'
                    row.update(begin_s=seconds(begin), end_s=seconds(end_time))
                    preceding = last_audio.get(asset)
                    if preceding and preceding[0] is not None and begin < preceding[0]:
                        issue('warning', 'audio-overlap-or-rewind', ref, 'Reused audio begins before its last clip ended.',
                              previous=preceding[1], previous_end_s=seconds(preceding[0]), begin_s=seconds(begin))
                    last_audio[asset] = (end_time, ref)
                    if target is not None:
                        for i in range(target[0], target[1]):
                            doc.recordings[i].append(number)
                    if end_time is not None:
                        length = end_time - begin
                except ValueError as exc:
                    issue('error', 'invalid-audio', ref, str(exc), src=audio_uri)
            if length is None:
                duration_known = False
            else:
                known += length
            row['duration_s'] = seconds(length)
        chapter['duration_s'] = seconds(known) if duration_known else None
        chapter['known_clip_sum_s'] = seconds(known)
        if overlay_id:
            check_duration(overlay_id, known if duration_known else None, chapter.get('overlay', docpath))
        known_total += known
        total_known = total_known and duration_known
        for run, links, recordings in zip(doc.runs, doc.owners, doc.recordings):
            chapter['runs'].append(dict(**run, targeted_by=links, recorded_by=recordings))
        missing = [r['index'] for r in chapter['runs'] if not r['targeted_by']]
        if missing:
            issue('warning', 'unmapped-text', docpath, 'Eligible text has no overlay target.', runs=missing)
        chapter['coverage'] = dict(eligible=len(doc.runs), targeted=sum(map(bool, doc.owners)),
                                   recorded=sum(map(bool, doc.recordings)))
    result['duration_s'] = seconds(known_total) if total_known else None
    result['known_clip_sum_s'] = seconds(known_total)
    check_duration('', known_total if total_known else None, package)
    result['counts'] = dict(Counter(d['severity'] for d in result['diagnostics']))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('epub', type=Path)
    parser.add_argument('-o', '--output', type=Path, help='write JSON to this file (default stdout)')
    parser.add_argument('--probe-audio', action='store_true',
                        help='decode each local audio asset with FFprobe, verify clocks and resolve omitted ends')
    args = parser.parse_args()
    try:
        if args.output and args.output.resolve() == args.epub.resolve():
            raise ValueError('output must differ from input')
        probe = shutil.which('ffprobe') if args.probe_audio else None
        if args.probe_audio and probe is None:
            raise ValueError('--probe-audio requires FFprobe on PATH')
        with ZipFile(args.epub) as package:
            result = audit(package, probe)
        payload = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
        if args.output:
            with NamedTemporaryFile('w', encoding='utf-8', dir=args.output.parent, delete=False) as handle:
                temporary = handle.name
                try:
                    handle.write(payload)
                    handle.flush()
                    os.replace(temporary, args.output)
                finally:
                    if os.path.exists(temporary):
                        os.unlink(temporary)
        else:
            sys.stdout.write(payload)
        counts = result['counts']
        print(f"{len(result['chapters'])} spine items; {sum(len(c['passages']) for c in result['chapters'])} passages; "
              f"{counts.get('error', 0)} errors, {counts.get('warning', 0)} warnings; duration {result['duration_s']} s",
              file=sys.stderr)
        return int(bool(counts.get('error') or counts.get('warning')))
    except (OSError, BadZipFile, RuntimeError, ValueError) as exc:
        print(f'Cannot audit EPUB: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
