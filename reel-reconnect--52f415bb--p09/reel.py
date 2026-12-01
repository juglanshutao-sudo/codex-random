"""Reel Reconnect • plan, inspect, and apply reviewed OTIO media mappings."""
import argparse
import copy
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction
from urllib.parse import urlsplit, unquote, quote

import opentimelineio as otio
from media import digest, probe, rate


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, data):
    with path.open('x', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write('\n')


def schema(node):
    return node.get('OTIO_SCHEMA', '').partition('.')[0]


def clips(node, location='tracks', issue=None, kind='Video'):
    if node.get('effects'):
        issue = 'effects require manual conform'
    if schema(node) == 'Clip':
        yield location, node, issue if kind == 'Video' else 'non-video track'
    else:
        items = node.get('children', [])
        for index, child in enumerate(items):
            neighbors = items[max(0, index-1):index] + items[index+1:index+2]
            handles = any(schema(other) == 'Transition' for other in neighbors)
            reason = 'transition handles require manual conform' if handles else issue
            yield from clips(child, f'{location}/{index}', reason, node.get('kind', kind))


def active(clip):
    if 'media_references' in clip:
        key = clip['active_media_reference_key']
        return key, clip['media_references'][key]
    return 'DEFAULT_MEDIA', clip['media_reference']


def local_path(url):
    if PureWindowsPath(url).drive:
        return PureWindowsPath(url)
    if url.startswith("/") and not url.startswith("//"):
        return PurePosixPath(url)
    parsed = urlsplit(url)
    if parsed.scheme not in ('', 'file') or parsed.netloc not in ('', 'localhost') or parsed.query or parsed.fragment:
        return None
    return PurePosixPath(unquote(parsed.path))


def source_use(clip, ref):
    available = ref.get('available_range')
    needed = clip.get('source_range') or available
    if not needed:
        raise ValueError('unknown used range')
    start, duration = needed['start_time'], needed['duration']
    origin = available['start_time'] if available else None
    fps = rate((origin or start)['rate'])

    def frame(time):
        return Fraction(str(time['value'])) * fps / rate(time['rate'])

    begin, length = frame(start), frame(duration)
    if length <= 0:
        raise ValueError('empty source range')
    meta = ref.get('metadata', {})
    return dict(reel=meta.get('reel') or meta.get('reel_name') or meta.get('tape_name'),
                start=str(begin), end=str(begin + length), rate=str(fps),
                origin=str(frame(origin)) if origin else None)


def scan_timeline(doc, source):
    groups = {}
    skipped = []
    if schema(doc) != 'Timeline':
        raise ValueError('expected a native OTIO Timeline')
    for loc, clip, issue in clips(doc['tracks']):
        key, ref = active(clip)
        for inactive in sorted(set(clip.get('media_references', {})) - {key}):
            skipped.append(dict(location=loc, slot=inactive, why='inactive reference'))
        if schema(ref) != 'ExternalReference':
            skipped.append(dict(location=loc, slot=key, why=schema(ref)))
            continue
        old = ref['target_url']
        path = local_path(old)
        if not path or not path.name:
            skipped.append(dict(location=loc, slot=key, why='nonlocal or empty URL'))
            continue
        if isinstance(path, PurePosixPath) and (source.parent / path).is_file():
            skipped.append(dict(location=loc, slot=key, why='source already online'))
            continue
        group = groups.setdefault((old, key), dict(url=old, slot=key, basename=path.name, uses=[]))
        use = dict(location=loc, clip=clip.get('name', ''))
        if issue:
            use['issue'] = issue
        else:
            try:
                use.update(source_use(clip, ref))
            except (ValueError, ZeroDivisionError) as error:
                use['issue'] = str(error)
        group['uses'].append(use)
    return list(groups.values()), skipped


def evaluate(group, info):
    reasons = []
    for use in group['uses']:
        loc = use['location']
        if 'issue' in use:
            reasons.append(f"{loc}: {use['issue']}")
            continue
        if use.get('reel') and info.get('reel') and use['reel'] != info['reel']:
            reasons.append(f'{loc}: reel tag mismatch')
        if use['rate'] != info['fps']:
            reasons.append(f'{loc}: frame rate mismatch')
            continue
        origin = Fraction(use['origin']) if use['origin'] is not None else None
        tc = info['timecode_frame']
        if tc is None and origin != 0:
            reasons.append(f'{loc}: cannot establish source time origin')
            continue
        if tc is not None and origin is not None and tc != origin:
            reasons.append(f'{loc}: timecode disagrees with source origin')
            continue
        base = tc or 0
        if Fraction(use['start']) < base or Fraction(use['end']) > base + info['frames']:
            reasons.append(f'{loc}: required range outside candidate frames')
    return reasons


def plan(source, root, base):
    if not root.is_dir():
        raise ValueError('media root is not a directory')
    before = digest(source)
    otio.adapters.read_from_file(str(source), adapter_name='otio_json', media_linker_name=otio.media_linker.MediaLinkingPolicy.DoNotLinkMedia)
    doc = read_json(source)
    if digest(source) != before:
        raise ValueError('timeline changed while reading')
    groups, skipped = scan_timeline(doc, source)
    names = {group['basename'] for group in groups}
    files = {name: [] for name in names}
    scan_issues = []

    def scan_error(error):
        scan_issues.append(str(error))

    for directory, dirs, leaves in os.walk(root, onerror=scan_error):
        dirs.sort()
        for leaf in sorted(names.intersection(leaves)):
            p = Path(directory, leaf)
            if p.is_symlink() or not p.is_file():
                scan_issues.append(f'skipped non-regular candidate: {p.relative_to(root)}')
                continue
            try:
                record = dict(info=probe(p))
            except (ValueError, OSError, KeyError, ZeroDivisionError, subprocess.SubprocessError) as error:
                record = dict(error=str(error))
            files[leaf].append(dict(path=p.relative_to(root).as_posix(), **record))
    for i, group in enumerate(groups, 1):
        group['id'] = f'G{i:03}'
        group['candidates'] = []
        old_parts = local_path(group['url']).parts
        for file in sorted(files[group['basename']], key=lambda entry:entry['path']):
            parts = PurePosixPath(file['path']).parts
            common = 0
            for a, b in zip(reversed(parts), reversed(old_parts)):
                if a != b:
                    break
                common += 1
            reasons = [file['error']] if 'error' in file else evaluate(group, file['info'])
            group['candidates'].append(dict(**file, suffix_components=common, reasons=reasons))
        viable = sum(not c['reasons'] for c in group['candidates'])
        group['status'] = 'ambiguous' if viable > 1 else 'one-compatible' if viable else (
            'no-compatible' if group['candidates'] else 'missing')
    return dict(format=1, source=os.path.relpath(source, base), media_root=os.path.relpath(root, base), source_sha256=before,
                groups=groups, skipped=skipped, scan_issues=scan_issues)


def summary(data):
    for group in data['groups']:
        print(f"{group['id']}  {group['status']:15} {group['url']}")
        for candidate in group['candidates']:
            why = ', '.join(candidate['reasons']) or 'compatible, needs confirmation'
            info = candidate.get('info', {})
            detail = f"{info['frames']}f @ {info['fps']} • TC {info.get('timecode') or '?'} • reel {info.get('reel') or '?'}" if info else ''
            print(f"      {candidate['path']}   {detail}   {why}")
    for item in data['scan_issues']:
        print('scan:', item)
    print(f"{len(data['groups'])} source groups • {len(data['skipped'])} preserved reference slots")


def apply(data, choices, dest, base):
    if data.get('format') != 1:
        raise ValueError('unknown plan format')
    source = (base / data['source']).resolve()
    root = (base / data['media_root']).resolve()
    if dest.exists():
        raise ValueError('output package already exists')
    if digest(source) != data['source_sha256']:
        raise ValueError('source changed after plan')
    current = plan(source, root, base)
    if current != data:
        raise ValueError('media inventory or plan changed; create a fresh plan')
    doc = read_json(source)
    if digest(source) != data['source_sha256']:
        raise ValueError('source changed while applying')
    nodes = {loc:clip for loc, clip, _ in clips(doc['tracks'])}
    receipt = []
    original = copy.deepcopy(doc)
    changes = []
    for group in data['groups']:
        selected = choices.pop(group['id'], None)
        if selected is None:
            receipt.append(dict(group=group['id'], status='kept offline', original=group['url']))
            continue
        file = next((f for f in group['candidates'] if f['path'] == selected and not f['reasons']), None)
        if not file:
            raise ValueError(f"{group['id']}: choice must name a compatible candidate in this plan")
        media = root / selected
        if digest(media) != file['info']['sha256']:
            raise ValueError('selected media changed')
        for use in group['uses']:
            _, ref = active(nodes[use['location']])
            changes.append((use['location'], group['slot'], 'target_url', ref['target_url']))
            ref['target_url'] = quote(os.path.relpath(media, dest))
        receipt.append(dict(group=group['id'], status='linked', original=group['url'],
                            target=quote(os.path.relpath(media, dest)), sha256=file['info']['sha256'], uses=group['uses']))
    if choices:
        raise ValueError('unknown group: ' + ', '.join(choices))
    # Existing relative URLs are relative to the timeline's parent. Rebase
    # them across this export so unchanged offline/online/proxy slots retain
    # the same filesystem meaning. Preserve the exact source spelling in the audit.
    rebased = []
    selected_slots = {(loc, slot) for loc, slot, _, _ in changes}
    for loc, clip in nodes.items():
        slots = clip.get('media_references') or dict([active(clip)])
        for slot, ref in slots.items():
            field = {'ExternalReference':'target_url', 'ImageSequenceReference':'target_url_base'}.get(schema(ref))
            if not field or (loc, slot) in selected_slots:
                continue
            old = ref.get(field, '')
            path = local_path(old)
            if not old or not isinstance(path, PurePosixPath) or path.is_absolute():
                continue
            new = quote(os.path.relpath(source.parent / path, dest))
            if old.endswith('/'):
                new += '/'
            changes.append((loc, slot, field, old))
            ref[field] = new
            rebased.append(dict(location=loc, slot=slot, field=field, original=old, target=new))
    temp = Path(tempfile.mkdtemp(prefix='.reel-', dir=dest.parent))
    try:
        output = temp / 'reconnected.otio'
        write_json(output, doc)
        reopened = otio.adapters.read_from_file(str(output), adapter_name='otio_json', media_linker_name=otio.media_linker.MediaLinkingPolicy.DoNotLinkMedia)
        check = read_json(output)
        reread_nodes = {loc:clip for loc, clip, _ in clips(check['tracks'])}
        for loc, slot, field, old in changes:
            clip = reread_nodes[loc]
            ref = clip['media_references'][slot] if 'media_references' in clip else clip['media_reference']
            ref[field] = old
        if check != original:
            raise ValueError('structure check failed')
        write_json(temp/'receipt.json', dict(timeline_sha256=data['source_sha256'],
                   output_sha256=digest(output), reopened_clips=len(reopened.find_clips()), decisions=receipt, rebased=rebased))
        temp.rename(dest)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    print(f'{len(selected_slots)} clip references linked • {dest}')


def verify_package(directory):
    """Reopen a handoff and verify every confirmed clip and media byte stream."""
    receipt = read_json(directory / "receipt.json")
    timeline = directory / "reconnected.otio"
    if digest(timeline) != receipt["output_sha256"]:
        raise ValueError("timeline no longer matches the handoff receipt")
    obj = otio.adapters.read_from_file(str(timeline), adapter_name="otio_json",
                                       media_linker_name=otio.media_linker.MediaLinkingPolicy.DoNotLinkMedia)
    count = len(obj.find_clips())
    if count != receipt["reopened_clips"]:
        raise ValueError("clip count disagrees with receipt")
    nodes = {loc:clip for loc,clip,_ in clips(read_json(timeline)["tracks"])}
    linked = {}
    for decision in receipt["decisions"]:
        if decision["status"] == "kept offline":
            continue
        if decision["status"] != "linked":
            raise ValueError("unknown handoff status")
        target = decision["target"]
        local = local_path(target)
        if not isinstance(local,PurePosixPath) or local.is_absolute():
            raise ValueError("expected relative handoff target")
        if target not in linked:
            linked[target] = digest(directory / local)
        if linked[target] != decision["sha256"]:
            raise ValueError(f"media digest mismatch: {target}")
        for use in decision["uses"]:
            if active(nodes[use["location"]])[1]["target_url"] != target:
                raise ValueError(f"clip reference disagrees with receipt: {use['location']}")
    return dict(clips=count,verified_media=len(linked),offline_groups=sum(
        row["status"]=="kept offline" for row in receipt["decisions"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='command', required=True)
    p = cmds.add_parser('plan', help='scan offline media and write a new plan')
    p.add_argument('source', type=Path)
    p.add_argument('root', type=Path)
    p.add_argument('plan', type=Path)
    s = cmds.add_parser('show', help='show evidence from a saved plan')
    s.add_argument('plan', type=Path)
    a = cmds.add_parser('apply', help='write a new package with the edited timeline and receipt')
    a.add_argument('plan', type=Path)
    a.add_argument('destination', type=Path)
    a.add_argument('--choose', action='append', metavar='GROUP=PATH', default=[])
    v = cmds.add_parser("verify",help="check current timeline and linked files against a saved handoff")
    v.add_argument("directory",type=Path)
    args = parser.parse_args()
    if args.command == 'plan':
        data = plan(args.source.resolve(), args.root.resolve(), args.plan.resolve().parent)
        write_json(args.plan, data)
        summary(data)
    elif args.command == "verify":
        print(json.dumps(verify_package(args.directory),indent=2))
    elif args.command == 'show':
        summary(read_json(args.plan))
    else:
        choices = {}
        for pair in args.choose:
            key, sep, value = pair.partition('=')
            if not sep or not value or key in choices:
                raise ValueError(f'invalid or repeated choice {pair}')
            choices[key] = value
        apply(read_json(args.plan), choices, args.destination.absolute(), args.plan.resolve().parent)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, otio.exceptions.OTIOError) as error:
        sys.exit(f'reel: {error}')
