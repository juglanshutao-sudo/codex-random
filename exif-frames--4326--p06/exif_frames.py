"""Map COCO geometry between a JPEG's stored raster and EXIF display frame."""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image


def check(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value):
    return type(value) is int


def finite(value):
    return integer(value) or (type(value) is float and math.isfinite(value))


def obj(value, label):
    check(isinstance(value, dict), f"{label} must be an object")
    return value


def items(value, label):
    check(isinstance(value, list), f"{label} must be an array")
    return value


@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    orientation: int

    def __post_init__(self):
        check(all(integer(v) and v > 0 for v in (self.width, self.height)),
              "raw dimensions must be positive integers")
        check(integer(self.orientation) and 1 <= self.orientation <= 8,
              "orientation must be an integer from 1 to 8")

    @property
    def output_size(self):
        if self.orientation >= 5:
            return self.height, self.width
        return self.width, self.height

    def reverse(self):
        return Frame(*self.output_size, {6: 8, 8: 6}.get(self.orientation, self.orientation))

    def point(self, x, y, *, pixel=False):
        # Edge coordinates extend to W/H. Pixel indices end at W-1/H-1.
        w, h = self.width - int(pixel), self.height - int(pixel)
        check(finite(x) and finite(y) and 0 <= x <= w and 0 <= y <= h,
              f"point ({x}, {y}) outside [0,{w}] × [0,{h}]")
        if self.orientation >= 5:
            x, y, w, h = y, x, h, w
        if self.orientation in (2, 3, 6, 7):
            x = w - x
        if self.orientation in (3, 4, 7, 8):
            y = h - y
        return x, y

    def box(self, box):
        check(isinstance(box, list) and len(box) == 4 and all(map(finite, box)),
              "bbox requires four finite COCO XYWH numbers")
        x, y, w, h = box
        check(w > 0 and h > 0, "bbox must have positive width and height")
        a = self.point(x, y)
        b = self.point(x+w, y+h)
        # The eight orthogonal maps preserve lengths exactly up to axis exchange.
        ow, oh = (h, w) if self.orientation >= 5 else (w, h)
        return [min(a[0], b[0]), min(a[1], b[1]), ow, oh]


def records(document, key):
    return items(obj(document, "document").get(key), key)


def images(document):
    seen = set()
    for i, image in enumerate(records(document, "images")):
        label = f"images[{i}]"
        obj(image, label)
        name, image_id = image.get("file_name"), image.get("id")
        check(isinstance(name, str) and name, f"{label} needs a file_name")
        check(integer(image_id) and image_id not in seen, f"{label} needs a unique integer id")
        seen.add(image_id)
        yield image, name


def photo_frame(root, name):
    rel = Path(name)
    path = (root / rel).resolve()
    check(not rel.is_absolute() and path.is_relative_to(root.resolve()), f"{name}: outside photo root")
    with Image.open(path) as image:
        check(image.format == "JPEG", f"{name}: expected a JPEG source")
        return Frame(image.width, image.height, image.getexif().get(274, 1))


def scan(document, root):
    result = {}
    for _, name in images(document):
        if name not in result:
            result[name] = photo_frame(root, name)
    return result


def manifest(frames):
    return {"version": 1, "images": [
        {"file_name": name, "raw_width": frame.width, "raw_height": frame.height,
         "orientation": frame.orientation} for name, frame in frames.items()
    ]}


def read_manifest(document):
    check(obj(document, "manifest").get("version") == 1, "manifest version must be 1")
    result = {}
    for i, row in enumerate(records(document, "images")):
        obj(row, f"manifest images[{i}]")
        name = row.get("file_name")
        check(isinstance(name, str) and name and name not in result,
              f"manifest images[{i}] requires a unique file_name")
        result[name] = Frame(row.get("raw_width"), row.get("raw_height"), row.get("orientation"))
    return result


def map_mask(mask, frame):
    """Transform a COCO uncompressed column-major RLE without changing its labels."""
    check(mask.get("size") == [frame.height, frame.width], "RLE dimensions disagree with source frame")
    counts = mask.get("counts")
    check(isinstance(counts, list) and all(integer(n) and n >= 0 for n in counts),
          "expected uncompressed RLE with nonnegative integer counts")
    total = frame.width * frame.height
    check(sum(counts) == total, "RLE counts do not cover exactly the source raster")
    check(total <= 32_000_000, "RLE mask exceeds 32 million pixel limit")
    flat = bytearray(total)
    start = 0
    for index, count in enumerate(counts):
        if index % 2:
            flat[start:start + count] = bytes([1]) * count
        start += count
    transpose = Image.Transpose
    raster = Image.frombytes("L", (frame.height, frame.width), bytes(flat)).transpose(transpose.TRANSPOSE)
    transforms = (None, transpose.FLIP_LEFT_RIGHT, transpose.ROTATE_180, transpose.FLIP_TOP_BOTTOM,
                  transpose.TRANSPOSE, transpose.ROTATE_270, transpose.TRANSVERSE, transpose.ROTATE_90)
    move = transforms[frame.orientation - 1]
    if move is not None:
        raster = raster.transpose(move)
    packed = raster.transpose(transpose.TRANSPOSE).tobytes()
    encoded = [0] if packed[0] else []
    encoded.extend(match.end() - match.start() for match in re.finditer(rb"\x00+|\x01+", packed))
    return {"size": [raster.height, raster.width], "counts": encoded}


def map_shapes(annotation, frame):
    present = any(key in annotation for key in ("bbox", "keypoints", "segmentation"))
    check(present, "expected bbox, keypoints or polygon segmentation")
    if "bbox" in annotation:
        annotation["bbox"] = frame.box(annotation["bbox"])
    if "keypoints" in annotation:
        points = items(annotation["keypoints"], "keypoints")
        check(len(points) % 3 == 0, "keypoints requires x,y,visibility triples")
        for i in range(0, len(points), 3):
            x, y, v = points[i:i+3]
            check(integer(v) and v in (0, 1, 2), "visibility must be 0, 1 or 2")
            check(integer(x) and integer(y), "COCO keypoint indices must be integers")
            if v:
                points[i:i+2] = frame.point(x, y, pixel=True)
            else:
                check((x, y) == (0, 0), "unlabeled keypoint requires 0,0,0")
    if "segmentation" in annotation:
        contours = annotation["segmentation"]
        if isinstance(contours, dict):
            annotation["segmentation"] = map_mask(contours, frame)
            return
        check(isinstance(contours, list), "expected polygon list or uncompressed RLE mask")
        for contour in contours:
            check(isinstance(contour, list) and len(contour) >= 6 and len(contour) % 2 == 0,
                  "polygon requires at least three XY pairs")
            for i in range(0, len(contour), 2):
                contour[i:i+2] = frame.point(*contour[i:i+2])


def geometry_digest(frames):
    rows = [[name, f.width, f.height, f.orientation] for name, f in sorted(frames.items())]
    encoded = json.dumps(rows, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def convert(document, frames, source):
    used = {}
    for _, name in images(document):
        check(name in frames, f"missing metadata for {name}")
        used[name] = frames[name]
    digest = geometry_digest(used)
    if "exif_frames" in document:
        prior = obj(document["exif_frames"], "exif_frames")
        check(prior.get("version") in (1, 2) and prior.get("frame") == source,
              "input frame marker disagrees with --from")
        if prior["version"] == 2:
            check(prior.get("geometry_sha256") == digest,
                  "geometry fingerprint mismatch: file names, raw sizes or orientations changed")
    mapping = {}
    for image, name in images(document):
        frame = frames[name] if source == "raw" else frames[name].reverse()
        size = (image.get("width"), image.get("height"))
        check(all(map(integer, size)) and size == (frame.width, frame.height),
              f"{name}: declared dimensions {size} disagree with {source} dimensions "
              f"{(frame.width, frame.height)}")
        image["width"], image["height"] = frame.output_size
        mapping[image["id"]] = frame
    seen = set()
    for i, annotation in enumerate(records(document, "annotations")):
        obj(annotation, f"annotations[{i}]")
        image_id, ann_id = annotation.get("image_id"), annotation.get("id")
        check(integer(ann_id) and ann_id not in seen, f"annotations[{i}]: duplicate or invalid id")
        seen.add(ann_id)
        check(integer(image_id) and image_id in mapping, f"annotation {ann_id}: unknown image_id")
        try:
            map_shapes(annotation, mapping[image_id])
        except ValueError as error:
            raise ValueError(f"annotation {ann_id}, image {image_id}: {error}") from error
    document["exif_frames"] = {"version": 2, "geometry_sha256": digest,
                               "frame": "display" if source == "raw" else "raw"}
    return document


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, f"duplicate JSON key {key}")
        result[key] = value
    return result


def read_document(path):
    with path.open(encoding="utf-8") as source:
        return obj(json.load(source, object_pairs_hook=unique_keys), str(path))


def write_result(document, output):
    if output is None:
        print(json.dumps(document, ensure_ascii=False, allow_nan=False, indent=2))
        return
    # Publish a complete new file using an atomic, no-overwrite hard link.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent,
                                     delete=False) as temp:
        try:
            json.dump(document, temp, ensure_ascii=False, allow_nan=False, indent=2)
            temp.write("\n")
            temp.close()
            os.link(temp.name, output)
        finally:
            Path(temp.name).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    inspect = subs.add_parser("inspect", help="read JPEG dimensions and orientation into a manifest")
    move = subs.add_parser("map", help="convert all standard COCO geometry to the other frame")
    for command in (inspect, move):
        command.add_argument("dataset", type=Path, help="COCO instance/keypoint JSON file")
        command.add_argument("-o", "--output", type=Path, help="new JSON path (default: stdout)")
    inspect.add_argument("--photos", type=Path, required=True, help="root for COCO file_name paths")
    route = move.add_mutually_exclusive_group(required=True)
    route.add_argument("--photos", type=Path, help="read original JPEG headers from this root")
    route.add_argument("--manifest", type=Path, help="read an inspect manifest instead of photos")
    move.add_argument("--from", dest="source", choices=("raw", "display"), required=True)
    args = parser.parse_args(argv)
    try:
        data = read_document(args.dataset)
        frames = scan(data, args.photos) if args.photos else read_manifest(read_document(args.manifest))
        result = manifest(frames) if args.command == "inspect" else convert(data, frames, args.source)
        write_result(result, args.output)
    except (OSError, ValueError, OverflowError, Image.DecompressionBombError) as error:
        parser.exit(2, f"exif-frames: {error}\n")


if __name__ == "__main__":
    main()
