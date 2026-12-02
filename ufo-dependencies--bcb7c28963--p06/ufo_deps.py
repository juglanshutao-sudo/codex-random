"""Trace a selected UFO 3 layer and package the reachable editable glyphs."""
import argparse
from collections import Counter, deque
from dataclasses import dataclass
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import plistlib
import shutil
import struct
import sys
import tempfile
from types import SimpleNamespace
from xml.parsers.expat import ExpatError
import zlib

from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.ufoLib import UFOReader
from fontTools.ufoLib.errors import GlifLibError, UFOLibError
from fontTools.ufoLib.glifLib import readGlyphFromString
from PIL import Image


MAX_PNG_BYTES = 64 * 1024 * 1024
MAX_DECODED_PIXELS = 32_000_000
MAX_PNG_FRAMES = 512


class InputError(ValueError):
    pass


def plain_name(name):
    return isinstance(name, str) and bool(name) and name not in {".", ".."} and not any(
        c in name for c in ("/", "\\", "\x00", ":")
    )


def asset(folder, name):
    if not plain_name(name):
        raise InputError(f"expected a plain file or directory name, got {name!r}")
    candidate = folder / name
    if not candidate.resolve().is_relative_to(folder.resolve()):
        raise InputError(f"asset points outside {folder.name}: {name!r}")
    return candidate


def read_plist(path):
    try:
        return plistlib.loads(path.read_bytes())
    except (OSError, ValueError, ExpatError, plistlib.InvalidFileException) as err:
        raise InputError(f"cannot read {path.name}: {err}") from err


def layers(source):
    meta = read_plist(asset(source, "metainfo.plist"))
    if not isinstance(meta, dict) or meta.get("formatVersion") != 3:
        raise InputError("a directory UFO with formatVersion 3 is required")
    entries = read_plist(asset(source, "layercontents.plist"))
    if not isinstance(entries, list):
        raise InputError("layercontents.plist must contain a list")
    result, directories = {}, set()
    for entry in entries:
        if not isinstance(entry, list) or len(entry) != 2:
            raise InputError("invalid layer name and directory pair")
        name, directory = entry
        if not isinstance(name, str) or not name or name in result or not plain_name(directory):
            raise InputError(f"invalid or duplicate layer: {entry!r}")
        if directory != "glyphs" and not directory.startswith("glyphs."):
            raise InputError(f"invalid glyph directory: {directory!r}")
        if directory.casefold() in directories or (name == "public.default" and directory != "glyphs"):
            raise InputError(f"conflicting layer directory: {entry!r}")
        result[name] = directory
        directories.add(directory.casefold())
    if "glyphs" not in result.values():
        raise InputError("missing default glyphs directory")
    return result


def contents(folder):
    mapping = read_plist(asset(folder, "contents.plist"))
    if not isinstance(mapping, dict):
        raise InputError("contents.plist must be a glyph-to-file mapping")
    seen = set()
    for name, filename in mapping.items():
        if not name or not plain_name(filename) or not filename.endswith(".glif"):
            raise InputError(f"invalid glyph-to-file mapping: {name!r} -> {filename!r}")
        if filename.casefold() in seen:
            raise InputError(f"multiple glyph names map to file {filename!r}")
        seen.add(filename.casefold())
    return mapping


def digest(data):
    return hashlib.sha256(data).hexdigest()


@dataclass
class Glyph:
    filename: str
    data: bytes
    components: list
    image: str | None
    points: list
    attributes: dict


def load_glyph(folder, filename):
    data = asset(folder, filename).read_bytes()
    pen, info = RecordingPointPen(), SimpleNamespace()
    readGlyphFromString(data, info, pointPen=pen, validate=True)
    refs = []
    for op, args, kwargs in pen.value:
        if op == "addComponent":
            base, matrix = args
            if not all(math.isfinite(v) for v in matrix):
                raise InputError("non-finite component transform")
            refs.append({"base": base, "transform": list(matrix), **kwargs})
    image = getattr(info, "image", None)
    return Glyph(filename, data, refs, image["fileName"] if image else None, pen.value, vars(info))


def witness(parents, node):
    path = [node]
    while parents[path[-1]] is not None:
        path.append(parents[path[-1]])
    return path[::-1]


def cycle_witnesses(roots, nodes):
    """Iterative DFS. Only edges to active ancestors close a cycle."""
    visited, active, issues = set(), {}, []
    for root in roots:
        if root in visited or root not in nodes:
            continue
        path, stack = [], [(root, None)]
        while stack:
            name, children = stack[-1]
            if children is None:
                visited.add(name)
                active[name] = len(path)
                path.append(name)
                children = iter(dict.fromkeys(c["base"] for c in nodes[name].components))
                stack[-1] = name, children
            child = next(children, None)
            if child is None:
                stack.pop()
                path.pop()
                del active[name]
            elif child in active:
                issues.append({"kind": "cycle", "path": path + [child],
                               "cycle": path[active[child]:] + [child]})
            elif child in nodes and child not in visited:
                stack.append((child, None))
    return issues


def decode_png(data):
    """Decode every frame in its own Pillow image object after checking the work budget."""
    try:
        with Image.open(BytesIO(data), formats=["PNG"]) as png:
            frames = png.n_frames
            if not 1 <= frames <= MAX_PNG_FRAMES:
                raise InputError(f"PNG exceeds the {MAX_PNG_FRAMES:,}-frame limit")
            if png.width * png.height * frames > MAX_DECODED_PIXELS:
                raise InputError(f"PNG exceeds the {MAX_DECODED_PIXELS:,}-pixel decode limit")
            for frame in range(frames):
                png.seek(frame)
                png.load()
            return {"width": png.width, "height": png.height, "frames": frames}
    except (OSError, SyntaxError, EOFError, struct.error, Image.DecompressionBombError) as err:
        raise InputError(f"cannot decode PNG pixels: {err}") from err


def read_image(source, name):
    path = asset(asset(source, "images"), name)
    with path.open("rb") as stream:
        data = stream.read(MAX_PNG_BYTES + 1)
    if len(data) > MAX_PNG_BYTES:
        raise InputError("PNG exceeds the 64 MiB encoded image limit")
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise InputError("expected PNG signature")
    pos, types = 8, set()
    while pos + 12 <= len(data):
        size, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + size
        if end + 4 > len(data):
            raise InputError("truncated PNG chunk")
        expected_crc = struct.unpack_from(">I", data, end)[0]
        if zlib.crc32(memoryview(data)[pos + 4:end]) != expected_crc:
            raise InputError(f"invalid PNG checksum for {kind!r}")
        if pos == 8 and (kind != b"IHDR" or size != 13):
            raise InputError("missing PNG header")
        if pos == 8:
            width, height = struct.unpack_from(">II", data, pos + 8)
            if min(width, height) == 0 or width * height > MAX_DECODED_PIXELS:
                raise InputError(f"invalid PNG canvas or exceeds {MAX_DECODED_PIXELS:,}-pixel limit")
        types.add(kind)
        pos = end + 4
        if kind == b"IEND":
            if size != 0 or pos != len(data) or b"IDAT" not in types:
                raise InputError("incomplete PNG image")
            decode_png(data)
            return data
    raise InputError("truncated PNG or missing end")


def inspect(source, layer, roots):
    options = layers(source)
    if layer is None:
        layer = next(name for name, directory in options.items() if directory == "glyphs")
    if layer not in options:
        raise InputError(f"unknown layer {layer!r}. Available: {', '.join(options)}")
    folder = asset(source, options[layer])
    mapping = contents(folder)
    roots = sorted(set(roots))
    parents = dict.fromkeys(roots)
    nodes, issues, images = {}, [], {}
    queue = deque(roots)
    while queue:
        name = queue.popleft()
        if name not in mapping:
            issues.append({"kind": "missing-glyph", "path": witness(parents, name)})
            continue
        try:
            glyph = load_glyph(folder, mapping[name])
        except (OSError, ValueError, GlifLibError) as err:
            issues.append({"kind": "unreadable-glif", "path": witness(parents, name),
                           "file": mapping[name], "detail": str(err)})
            continue
        nodes[name] = glyph
        for ref in glyph.components:
            base = ref["base"]
            if base not in parents:
                parents[base] = name
                queue.append(base)
        if glyph.image and glyph.image not in images:
            try:
                images[glyph.image] = read_image(source, glyph.image)
            except (ValueError, OSError) as err:
                issues.append({"kind": "image", "path": witness(parents, name),
                               "file": glyph.image, "detail": str(err)})
    issues.extend(cycle_witnesses(roots, nodes))
    uses = Counter(ref["base"] for g in nodes.values() for ref in g.components)
    report = {
        "schema": 1, "source": source.name, "layer": layer, "layer_directory": options[layer],
        "roots": roots, "closed": not issues, "glyph_count": len(nodes),
        "component_occurrences": sum(uses.values()), "issues": issues,
        "images": {name: digest(data) for name, data in sorted(images.items())},
        "glyphs": {name: {"file": g.filename, "sha256": digest(g.data),
                          "components": g.components, "image": g.image,
                          "incoming_occurrences": uses[name], "via": parents[name]}
                   for name, g in sorted(nodes.items())},
    }
    return report, nodes, images


def write_plist(path, obj):
    path.write_bytes(plistlib.dumps(obj, sort_keys=True))


def package(source, destination, report, nodes, images):
    if destination.resolve().is_relative_to(source.resolve()):
        raise InputError("destination must be outside the source UFO")
    if destination.exists() or destination.is_symlink():
        raise InputError(f"destination already exists: {destination}")
    with tempfile.TemporaryDirectory(prefix=".ufo-deps-", dir=destination.parent) as temp:
        stage = Path(temp) / "subset.ufo"
        out_glyphs = stage / "glyphs"
        out_glyphs.mkdir(parents=True)
        write_plist(stage / "metainfo.plist", {"creator": "org.ufo-dependencies", "formatVersion": 3})
        write_plist(stage / "layercontents.plist", [["public.default", "glyphs"]])
        write_plist(out_glyphs / "contents.plist", {name: g.filename for name, g in nodes.items()})
        info = asset(source, "fontinfo.plist")
        if info.exists():
            shutil.copyfile(info, stage / info.name)
        for glyph in nodes.values():
            (out_glyphs / glyph.filename).write_bytes(glyph.data)
        if images:
            (stage / "images").mkdir()
            for name, data in images.items():
                (stage / "images" / name).write_bytes(data)
        point_operations = 0
        decoded_images = {}
        with UFOReader(stage, validate=True) as reader:
            reader.readInfo(SimpleNamespace())
            subset = reader.getGlyphSet()
            if set(subset.keys()) != set(nodes):
                raise InputError("reopened subset has a different glyph inventory")
            expected_refs = {name: [c["base"] for c in g.components] for name, g in nodes.items()}
            if subset.getComponentReferences() != expected_refs:
                raise InputError("reopened component reference graph differs")
            for name, glyph in nodes.items():
                if subset.getGLIF(name) != glyph.data:
                    raise InputError(f"reopened GLIF differs: {name}")
                pen, attributes = RecordingPointPen(), SimpleNamespace()
                subset.readGlyph(name, attributes, pointPen=pen, validate=True)
                if pen.value != glyph.points or vars(attributes) != glyph.attributes:
                    raise InputError(f"reopened glyph drawing or attributes differ: {name}")
                point_operations += len(pen.value)
            for name, data in images.items():
                reopened = reader.readImage(name)
                if reopened != data:
                    raise InputError(f"reopened image differs: {name}")
                decoded_images[name] = decode_png(reopened)
        if destination.exists() or destination.is_symlink():
            raise InputError(f"destination already exists: {destination}")
        stage.rename(destination)
    report["output"] = str(destination)
    report["verified"] = {"reopened_glyphs": len(nodes), "reopened_images": len(images),
                          "default_layer": "public.default", "point_pen_operations": point_operations,
                          "images": decoded_images}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("layers", help="list source layer names and directories")
    listing.add_argument("source", type=Path)
    for command in ("trace", "pack"):
        action = commands.add_parser(command, help={"trace": "trace the selected glyphs",
                                         "pack": "write and reopen their editable subset"}[command])
        action.add_argument("source", type=Path)
        action.add_argument("glyph", nargs="+", help="root glyph names (case sensitive)")
        action.add_argument("--layer", help="layer name; defaults to the glyphs directory")
        if command == "pack":
            action.add_argument("--output", type=Path, required=True, help="new UFO directory")
    args = parser.parse_args(argv)
    try:
        if args.command == "layers":
            result = {"layers": layers(args.source)}
        else:
            result, nodes, images = inspect(args.source, args.layer, args.glyph)
            if result["closed"] and args.command == "pack":
                package(args.source, args.output, result, nodes, images)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if result.get("closed", True) else 1
    except (ValueError, OSError, UFOLibError, ExpatError, plistlib.InvalidFileException) as err:
        print(f"ufo-deps: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
