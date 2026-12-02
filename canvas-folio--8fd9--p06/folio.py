#!/usr/bin/env python3
"""Create and inspect a static, self-contained set of IIIF folio assets."""

import argparse
import ctypes
import errno
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import urlsplit

from PIL import Image

CONTEXT = "http://iiif.io/api/presentation/3/context.json"
DIRECTIONS = {"left-to-right", "right-to-left", "top-to-bottom", "bottom-to-top"}
FORMATS = {"PNG": ("image/png", ".png"), "JPEG": ("image/jpeg", ".jpg")}
LANGUAGE = re.compile(
    r"[A-Za-z]{2,8}(?:-[A-Za-z]{4})?(?:-[A-Za-z]{2}|-[0-9]{3})?(?P<variants>(?:-[A-Za-z0-9]{5,8}|-[0-9][A-Za-z0-9]{3})*)"
)
KEY = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")
RIGHTS = {
    *(
        "http://creativecommons.org/licenses/" + name + "/4.0/"
        for name in ("by", "by-sa", "by-nd", "by-nc", "by-nc-sa", "by-nc-nd")
    ),
    "http://creativecommons.org/publicdomain/zero/1.0/",
    "http://creativecommons.org/publicdomain/mark/1.0/",
    *(
        "http://rightsstatements.org/vocab/" + name + "/1.0/"
        for name in (
            "InC",
            "InC-OW-EU",
            "InC-EDU",
            "InC-NC",
            "InC-RUU",
            "NoC-CR",
            "NoC-NC",
            "NoC-OKLR",
            "NoC-US",
            "CNE",
            "UND",
            "NKC",
        )
    ),
}


class Issue(ValueError):
    """An input or publication field needs the producer's attention."""


def require(ok, path, message):
    if not ok:
        raise Issue(f"{path}: {message}")


def load(path):
    def pairs(entries):
        obj = {}
        for key, value in entries:
            require(key not in obj, key, "duplicate JSON property")
            obj[key] = value
        return obj

    with path.open(encoding="utf-8") as src:
        return json.load(src, object_pairs_hook=pairs)


def fields(obj, where, required, optional=()):
    require(type(obj) is dict, where, "expected an object")
    for key in required:
        require(key in obj, where, f"missing {key}")
    unknown = obj.keys() - set(required) - set(optional)
    require(not unknown, where, f"unknown fields {sorted(unknown)}")


def string(value, where):
    require(isinstance(value, str) and value.strip(), where, "expected nonblank text")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise Issue(f"{where}: unpaired unicode surrogate") from None
    return value


def langmap(value, where):
    require(type(value) is dict and value, where, "expected nonempty language map")
    seen = set()
    for lang, entries in value.items():
        parsed = LANGUAGE.fullmatch(lang)
        if parsed:
            variants = parsed.group("variants").lower().split("-")[1:]
            require(
                len(variants) == len(set(variants)),
                where,
                f"repeated language variant in {lang!r}",
            )
        require(
            lang == "none" or parsed,
            where,
            f"unsupported language {lang!r}",
        )
        require(lang.lower() not in seen, where, f"duplicate language {lang!r}")
        seen.add(lang.lower())
        require(
            isinstance(entries, list) and entries,
            where,
            "expected nonempty list of strings",
        )
        for entry in entries:
            string(entry, where)
    return value


def base_url(value):
    value = string(value, "base_url").rstrip("/")
    url = urlsplit(value)
    require(
        url.scheme in {"http", "https"}
        and url.hostname
        and not url.username
        and re.fullmatch(r"[A-Za-z0-9.\-:\[\]]+", url.netloc),
        "base_url",
        "expected absolute HTTP(S) origin",
    )
    try:
        url.port
    except ValueError as exc:
        raise Issue(f"base_url: {exc}") from None
    require(
        not url.query and not url.fragment and not any(c in value for c in "?#"),
        "base_url",
        "query strings and fragments are unsupported",
    )
    require(
        all(
            re.fullmatch(r"[A-Za-z0-9._~-]+", s) and s not in {".", ".."}
            for s in url.path.split("/")[1:]
        ),
        "base_url",
        "expected plain URL path segments",
    )
    require(
        not any(c.isspace() or ord(c) < 32 for c in value),
        "base_url",
        "unexpected whitespace",
    )
    return value


def rights(uri):
    require(
        isinstance(uri, str) and uri in RIGHTS,
        "rights",
        "expected a supported canonical rights URI",
    )


def page_key(key, where):
    require(
        isinstance(key, str) and KEY.fullmatch(key),
        where,
        "expected lowercase ASCII page key",
    )


def local_file(root, relative, where):
    name = string(relative, where)
    pieces = name.split("/")
    require(
        all(piece not in ("", ".", "..") for piece in pieces)
        and not any(c in name for c in ("\\", ":", "\0")),
        where,
        "expected safe relative file path",
    )
    path = root
    for piece in pieces:
        path = path / piece
        require(not path.is_symlink(), where, f"symbolic link at {piece!r}")
    require(path.is_file(), where, f"missing file {name!r}")
    return path


def image_info(path, where):
    try:
        with Image.open(path) as image:
            require(image.format in FORMATS, where, "expected PNG or JPEG")
            image.verify()
        with Image.open(path) as image:
            require(
                getattr(image, "n_frames", 1) == 1, where, "expected single still image"
            )
            require(
                image.getexif().get(274, 1) == 1,
                where,
                "normalize EXIF orientation before publishing",
            )
            image.load()
            return image.width, image.height, *FORMATS[image.format]
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise Issue(f"{where}: unreadable image ({exc})") from None


def positive(value, where):
    require(type(value) is int and value > 0, where, "expected positive integer")
    return value


def text_annotations(base, key, transcript):
    out = []
    target = f"{base}/canvas/{key}"
    for lang, entries in transcript.items():
        for i, entry in enumerate(entries, 1):
            body = {"type": "TextualBody", "format": "text/plain", "value": entry}
            if lang != "none":
                body["language"] = lang
            out.append(
                {
                    "id": f"{base}/annotation/{key}/text/{lang}/{i}",
                    "type": "Annotation",
                    "motivation": "supplementing",
                    "body": body,
                    "target": target,
                }
            )
    return out


def annotation_page(base, key, role, items):
    return {"id": f"{base}/page/{key}/{role}", "type": "AnnotationPage", "items": items}


def canvas(base, key, label, w, h, mime, ext, transcript):
    target = f"{base}/canvas/{key}"
    body = {
        "id": f"{base}/images/{key}{ext}",
        "type": "Image",
        "format": mime,
        "width": w,
        "height": h,
    }
    ann = {
        "id": f"{base}/annotation/{key}/image",
        "type": "Annotation",
        "motivation": "painting",
        "body": body,
        "target": target,
    }
    result = {
        "id": target,
        "type": "Canvas",
        "label": label,
        "width": w,
        "height": h,
        "items": [annotation_page(base, key, "image", [ann])],
    }
    if transcript:
        result["annotations"] = [
            annotation_page(base, key, "text", text_annotations(base, key, transcript))
        ]
    return result


def compile_range(node, base, pages, used_keys, where="toc"):
    """Map a tree of chapter records and page keys to IIIF embedded Ranges."""
    fields(node, where, ["key", "label", "items"])
    key = node["key"]
    page_key(key, where + ".key")
    require(key not in used_keys, where + ".key", f"duplicate range key {key!r}")
    used_keys.add(key)
    label = langmap(node["label"], where + ".label")
    items = node["items"]
    require(
        type(items) is list and items,
        where + ".items",
        "expected chapter or page entries",
    )
    published = []
    direct_pages = set()
    for index, member in enumerate(items):
        field = f"{where}.items[{index}]"
        if isinstance(member, str):
            require(member in pages, field, f"unknown page key {member!r}")
            require(
                member not in direct_pages,
                field,
                f"duplicate page in section {member!r}",
            )
            direct_pages.add(member)
            published.append({"id": f"{base}/canvas/{member}", "type": "Canvas"})
        else:
            published.append(compile_range(member, base, pages, used_keys, field))
    return {
        "id": f"{base}/range/{key}",
        "type": "Range",
        "label": label,
        "items": published,
    }


def read_range(node, base, where="structures[0]"):
    """Decode this publisher's embedded Range tree back to the inventory form."""
    fields(node, where, ["id", "type", "label", "items"])
    require(node["type"] == "Range", where, "expected Range")
    prefix = base + "/range/"
    rid = string(node["id"], where + ".id")
    require(rid.startswith(prefix), where + ".id", "unexpected Range namespace")
    require(type(node["items"]) is list, where + ".items", "expected ordered items")
    entries = []
    for index, member in enumerate(node["items"]):
        field = f"{where}.items[{index}]"
        require(
            type(member) is dict, field, "expected Canvas reference or embedded Range"
        )
        if member.get("type") == "Canvas":
            fields(member, field, ["id", "type"])
            cid = string(member["id"], field + ".id")
            require(
                cid.startswith(base + "/canvas/"),
                field + ".id",
                "unexpected Canvas namespace",
            )
            entries.append(cid.removeprefix(base + "/canvas/"))
        else:
            entries.append(read_range(member, base, field))
    return {"key": rid.removeprefix(prefix), "label": node["label"], "items": entries}


def manifest(base, label, uri, direction, items, structure=None):
    doc = {
        "@context": CONTEXT,
        "id": base + "/manifest.json",
        "type": "Manifest",
        "label": label,
        "rights": uri,
        "behavior": ["paged"],
        "viewingDirection": direction,
        "items": items,
    }
    if structure is not None:
        doc["structures"] = [structure]
    return doc


def publish(stage, dest):
    # Linux renameat2 provides no-replace publication even if a second process creates an empty directory.
    if sys.platform.startswith("linux"):
        libc = ctypes.CDLL(None, use_errno=True)
        if hasattr(libc, "renameat2"):
            if (
                libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(dest), 1)
                == 0
            ):
                return
            code = ctypes.get_errno()
            if code not in (errno.ENOSYS, errno.EINVAL):
                raise OSError(code, os.strerror(code), str(dest))
    require(not os.path.lexists(dest), "output", "destination exists")
    os.rename(stage, dest)


def build(inventory, output, override=None):
    source = load(inventory)
    fields(
        source,
        "inventory",
        ["base_url", "label", "rights", "viewingDirection", "pages"],
        ["toc"],
    )
    base = base_url(source["base_url"] if override is None else override)
    label = langmap(source["label"], "label")
    rights(source["rights"])
    direction = source["viewingDirection"]
    require(
        isinstance(direction, str) and direction in DIRECTIONS,
        "viewingDirection",
        "unsupported direction",
    )
    pages = source["pages"]
    require(type(pages) is list and pages, "pages", "expected at least one page")
    require(not os.path.lexists(output), "output", "destination already exists")
    orders, keys = {}, set()
    for i, p in enumerate(pages):
        where = f"pages[{i}]"
        fields(
            p,
            where,
            ["key", "order", "label", "asset", "width", "height"],
            ["transcription"],
        )
        key = p["key"]
        page_key(key, where + ".key")
        require(key not in keys, where, f"duplicate key {key!r}")
        keys.add(key)
        order = positive(p["order"], where + ".order")
        require(order not in orders, where, f"duplicate order {order}")
        orders[order] = p
    require(
        sorted(orders) == list(range(1, len(pages) + 1)),
        "pages.order",
        "expected consecutive positions starting at 1",
    )
    structure = (
        compile_range(source["toc"], base, keys, set()) if "toc" in source else None
    )
    with tempfile.TemporaryDirectory(
        prefix=".canvas-folio-", dir=output.parent
    ) as temp:
        stage = Path(temp) / "publish"
        (stage / "images").mkdir(parents=True)
        items = []
        for n, p in sorted(orders.items()):
            key = p["key"]
            prefix = f"page {key}"
            src = local_file(inventory.parent, p["asset"], prefix + ".asset")
            page_label = langmap(p["label"], prefix + ".label")
            trans = (
                langmap(p["transcription"], prefix + ".transcription")
                if "transcription" in p
                else {}
            )
            # Inspect the bytes that will actually be published.
            copy = stage / "images" / (key + ".part")
            shutil.copyfile(src, copy)
            w, h, mime, ext = image_info(copy, prefix + ".asset")
            expected = (
                positive(p["width"], prefix + ".width"),
                positive(p["height"], prefix + ".height"),
            )
            require(
                expected == (w, h), prefix, f"declared {expected}, image is {(w, h)}"
            )
            copy.rename(copy.with_suffix(ext))
            items.append(canvas(base, key, page_label, w, h, mime, ext, trans))
        doc = manifest(base, label, source["rights"], direction, items, structure)
        (stage / "manifest.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        summary = inspect(stage)
        publish(stage, output)
    return summary


def single(items, where):
    require(
        type(items) is list and len(items) == 1 and type(items[0]) is dict,
        where,
        "expected one object",
    )
    return items[0]


def read_text(page, where):
    if "annotations" not in page:
        return {}
    layer = single(page["annotations"], where + ".annotations")
    entries = layer.get("items")
    require(
        type(entries) is list and entries,
        where + ".annotations",
        "missing text annotations",
    )
    text = {}
    for row in entries:
        require(
            type(row) is dict and type(row.get("body")) is dict,
            where,
            "missing text body",
        )
        body = row["body"]
        lang = body.get("language", "none")
        require(isinstance(lang, str), where, "invalid text language")
        text.setdefault(lang, []).append(string(body.get("value"), where + ".text"))
    return langmap(text, where + ".transcription")


def inspect(folder):
    mp = local_file(folder, "manifest.json", "manifest")
    doc = load(mp)
    fields(
        doc,
        "manifest",
        [
            "@context",
            "id",
            "type",
            "label",
            "rights",
            "behavior",
            "viewingDirection",
            "items",
        ],
        ["structures"],
    )
    mid = string(doc["id"], "manifest.id")
    require(mid.endswith("/manifest.json"), "manifest.id", "expected manifest.json URI")
    base = base_url(mid.removesuffix("/manifest.json"))
    label = langmap(doc["label"], "label")
    rights(doc["rights"])
    direction = doc["viewingDirection"]
    require(
        isinstance(direction, str) and direction in DIRECTIONS,
        "viewingDirection",
        "unsupported direction",
    )
    require(type(doc["items"]) is list and doc["items"], "items", "expected canvases")
    rebuilt, summary, keys, assets = [], [], set(), set()
    for i, item in enumerate(doc["items"], 1):
        where = f"canvas[{i}]"
        require(type(item) is dict, where, "expected object")
        cid = string(item.get("id"), where + ".id")
        key = cid.rsplit("/", 1)[-1]
        page_key(key, where)
        require(key not in keys, where, "duplicate canvas key")
        keys.add(key)
        page = single(item.get("items"), where + ".items")
        ann = single(page.get("items"), where + ".painting")
        body = ann.get("body")
        require(type(body) is dict, where + ".body", "expected image object")
        aid = string(body.get("id"), where + ".image.id")
        matches = [
            ext for _, ext in FORMATS.values() if aid == f"{base}/images/{key}{ext}"
        ]
        require(
            matches,
            where + ".image.id",
            "image ID must map to the corresponding local scan",
        )
        rel = "images/" + key + matches[0]
        img = local_file(folder, rel, where + ".image")
        w, h, mime, ext = image_info(img, where + ".image")
        plabel = langmap(item.get("label"), where + ".label")
        trans = read_text(item, where)
        expected = canvas(base, key, plabel, w, h, mime, ext, trans)
        # JSON boolean and number equality differ from Python's bool/int equality.
        require(
            json.dumps(item, sort_keys=True) == json.dumps(expected, sort_keys=True),
            where,
            "unexpected structure, image dimensions, annotation ID, or target",
        )
        rebuilt.append(expected)
        assets.add(img.name)
        summary.append(
            {
                "order": i,
                "key": key,
                "label": plabel,
                "width": w,
                "height": h,
                "image": rel,
                "transcriptions": sum(map(len, trans.values())),
            }
        )
    structure = None
    if "structures" in doc:
        toc = read_range(single(doc["structures"], "structures"), base)
        structure = compile_range(toc, base, keys, set(), "structures[0]")
    require(
        doc == manifest(base, label, doc["rights"], direction, rebuilt, structure),
        "manifest",
        "invalid header or identifier",
    )
    require(
        {f.name for f in (folder / "images").iterdir()} == assets,
        "images",
        "unexpected asset in publication",
    )
    result = {
        "manifest": mid,
        "rights": doc["rights"],
        "viewingDirection": direction,
        "pages": summary,
    }
    if structure is not None:
        result["toc"] = toc
    return result


def main():
    cli = argparse.ArgumentParser(
        description="Compile and inspect an ordered IIIF Presentation 3 folio."
    )
    cmd = cli.add_subparsers(dest="command", required=True)
    new = cmd.add_parser("build", help="create a new publication directory")
    new.add_argument("inventory", type=Path)
    new.add_argument("output", type=Path)
    new.add_argument("--base-url", help="override the public URL prefix for this build")
    check = cmd.add_parser(
        "check", help="reopen a Canvas Folio publication and inspect its local images"
    )
    check.add_argument("folder", type=Path)
    args = cli.parse_args()
    try:
        summary = (
            build(args.inventory, args.output, args.base_url)
            if args.command == "build"
            else inspect(args.folder)
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"canvas-folio: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
