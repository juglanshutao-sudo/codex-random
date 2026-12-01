#!/usr/bin/env python3
"""Inspect the path history in an ordered set of local OCI layer tar archives."""
import argparse
from contextlib import ExitStack
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tarfile


class LayerError(ValueError):
    """An archive or query is outside the supported namespace model."""


def canonical(raw):
    if raw.startswith("/"):
        raise LayerError(f"expected relative archive path: {raw!r}")
    parts = raw.split("/")
    if ".." in parts:
        raise LayerError(f"parent component in {raw!r}")
    return "/".join(p for p in parts if p not in ("", "."))


def parents(path):
    while path:
        path = path.rpartition("/")[0]
        yield path


def header_entry(tape, header, layer, hash_body):
    entry = dict(layer=layer, member=header.name, mode=format(header.mode, "04o"),
                 uid=header.uid, gid=header.gid, implicit=False,
                 mtime=header.pax_headers.get("mtime", str(header.mtime)))
    if header.isreg():
        entry.update(kind="file", size=header.size)
        if not hash_body:
            return entry
        digest = hashlib.sha256()
        with tape.extractfile(header) as content:
            for block in iter(lambda: content.read(128 * 1024), b""):
                digest.update(block)
        entry["sha256"] = digest.hexdigest()
    elif header.isdir():
        entry["kind"] = "dir"
    elif header.issym() or header.islnk():
        entry.update(kind="symlink" if header.issym() else "hardlink", target=header.linkname)
    elif header.ischr() or header.isblk():
        entry.update(kind="char" if header.ischr() else "block",
                     major=header.devmajor, minor=header.devminor)
    elif header.isfifo():
        entry["kind"] = "fifo"
    else:
        raise LayerError(f"unsupported header type {header.type!r} for {header.name!r}")
    return entry


def read_layer(filename, layer, query):
    entries, whites, opaque, implied = {}, {}, {}, {}
    seen = set()
    with ExitStack() as stack:
        raw = stack.enter_context(filename.open("rb"))
        signature = raw.read(2)
        raw.seek(0)
        stream = stack.enter_context(gzip.GzipFile(fileobj=raw)) if signature == b"\x1f\x8b" else raw
        tape = stack.enter_context(tarfile.open(fileobj=stream, mode="r:"))
        for header in tape:
            path = canonical(header.name)
            if header.size < 0:
                raise LayerError(f"negative size for {header.name!r}")
            if path in seen:
                raise LayerError(f"duplicate path {path!r}")
            seen.add(path)
            if not path and not header.isdir():
                raise LayerError("layer root must be a directory")
            directory, _, name = path.rpartition("/")
            for parent in parents(path):
                if parent.rpartition("/")[2].startswith(".wh."):
                    raise LayerError(f"reserved marker directory in {header.name!r}")
                implied.setdefault(parent, header.name)
            if name.startswith(".wh."):
                if not header.isreg() or header.size != 0:
                    raise LayerError(f"marker must be an empty regular file: {header.name!r}")
                if name == ".wh..wh..opq":
                    opaque[directory] = header.name
                else:
                    target = name[4:]
                    if target in ("", ".", "..") or target.startswith(".wh."):
                        raise LayerError(f"invalid whiteout target in {header.name!r}")
                    whites[(directory + "/" if directory else "") + target] = header.name
            else:
                entries[path] = header_entry(tape, header, layer, query is None or path == query)
        # tarfile stops on a bad later header as though it were end-of-archive.
        # Confirm POSIX end markers, padding and gzip trailer before publishing.
        stream.seek(tape.offset)
        if stream.read(1024) != bytes(1024):
            raise LayerError("invalid or missing tar end markers")
        for padding in iter(lambda: stream.read(128 * 1024), b""):
            if padding.strip(b"\0"):
                raise LayerError("unexpected data after tar end markers")
    for path in implied.keys() & entries.keys():
        if entries[path]["kind"] != "dir":
            raise LayerError(f"same-layer parent {path!r} must be a directory")
    return entries, whites, opaque, implied


class Namespace:
    def __init__(self, track=None):
        self.visible = {"": dict(kind="dir", layer=0, member=None, implicit=True)}
        self.track = track
        self.history = []

    def record(self, key, action, layer, cause, entry=None):
        if self.track == key:
            self.history.append(dict(action=action, layer=layer, cause=cause, entry=entry))

    def apply(self, layer, entries, whites, opaque, implied):
        # Work out all masks against the lower state before admitting new paths.
        removed = {}
        if whites or opaque or any(self.visible.get(k, {}).get("kind") == "dir"
                                   and v["kind"] != "dir" for k, v in entries.items()):
            for key in self.visible:
                if key in whites:
                    removed[key] = ("whiteout", whites[key])
                    continue
                for ancestor in parents(key):
                    if ancestor in whites:
                        removed[key] = ("whiteout", whites[ancestor])
                        break
                    if ancestor in opaque:
                        removed[key] = ("opaque", opaque[ancestor])
                        break
                    prior = entries.get(ancestor)
                    if prior is not None and prior["kind"] != "dir":
                        removed[key] = ("ancestor-replaced", prior["member"])
                        break

        # A parent header is optional. A link or regular-file parent requires an
        # explicit directory header or a lower-state mask before it can be reused.
        additions = dict(entries)
        for key, source in implied.items():
            if key in additions:
                continue
            inherited = None if key in removed else self.visible.get(key)
            if inherited is None:
                additions[key] = dict(kind="dir", layer=layer, member=source, implicit=True)
            elif inherited["kind"] != "dir":
                raise LayerError(f"lower parent {key!r} requires an explicit directory")

        for key, (action, cause) in removed.items():
            del self.visible[key]
            self.record(key, action, layer, cause)
        for key, value in additions.items():
            old = self.visible.get(key)
            action = "add" if old is None else "replace"
            if old and old["kind"] == value["kind"] == "dir":
                action = "directory-attributes"
            self.visible[key] = value
            self.record(key, action, layer, value["member"], value)


def replay(paths, at, query):
    if not 0 <= at <= len(paths):
        raise LayerError(f"--at must be in 0..{len(paths)}")
    space = Namespace(query)
    sources = []
    for layer, filename in enumerate(paths[:at], 1):
        try:
            space.apply(layer, *read_layer(filename, layer, query))
        except (OSError, EOFError, tarfile.TarError, ValueError) as error:
            raise LayerError(f"layer {layer}, {str(filename)!r}: {error}") from error
        sources.append({"layer": layer, "archive": str(filename)})
    result = dict(at=at, layers=sources)
    if query is None:
        result["entries"] = [dict(path="/" + k, **v) for k, v in sorted(space.visible.items())]
    else:
        result.update(path="/" + query, entry=space.visible.get(query), history=space.history)
    return result


def line_text(text):
    return json.dumps(text, ensure_ascii=True)


def present(report):
    lines = [f"Snapshot after {report['at']} layer(s)"]
    for layer in report["layers"]:
        lines.append(f"  L{layer['layer']}  {line_text(layer['archive'])}")
    if "entries" in report:
        lines.append("PATH   TYPE   SOURCE")
        for item in report["entries"]:
            detail = " (implied)" if item["implicit"] else ""
            lines.append(f"{line_text(item['path'])}  {item['kind']}  L{item['layer']}{detail}")
    else:
        entry = report["entry"]
        state = f"{entry['kind']} from L{entry['layer']}" if entry else "absent"
        lines.append(f"{line_text(report['path'])}  {state}")
        for event in report["history"]:
            lines.append(f"  L{event['layer']}  {event['action']}  {line_text(event['cause'])}")
        if entry:
            lines.append(json.dumps(entry, sort_keys=True, ensure_ascii=True))
        elif not report["history"]:
            lines.append("  No entry observed at this path.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list", help="list all visible paths and their source layer")
    trace = sub.add_parser("trace", help="explain the history of one path")
    trace.add_argument("path", help="image-relative path, e.g. /etc/app.conf")
    for command in (listing, trace):
        command.add_argument("layers", nargs="+", type=Path, help="layer archives, base first")
        command.add_argument("--at", type=int, metavar="N", help="stop after N layers; 0 is empty")
        command.add_argument("--json", action="store_true", help="emit a JSON report")
    args = parser.parse_args()
    try:
        query = canonical(args.path.lstrip("/")) if args.command == "trace" else None
        report = replay(args.layers, len(args.layers) if args.at is None else args.at, query)
    except LayerError as error:
        parser.exit(2, f"tar-lineage: {error}\n")
    print(json.dumps(report, indent=2) if args.json else present(report))


if __name__ == "__main__":
    main()
