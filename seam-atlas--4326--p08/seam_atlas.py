"""Cut WGS84 polylines at the antimeridian. Standard-library implementation."""
import argparse
import json
import math
import os
import sys
import tempfile
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path


def finite_number(value):
    if type(value) is int:
        return True
    if isinstance(value, Decimal):
        return value.is_finite()
    return type(value) is float and math.isfinite(value)


def rational(value):
    return Fraction(str(value)) if type(value) is float else Fraction(value)


def decimal_number(value):
    if value.denominator == 1:
        return value.numerator
    with localcontext() as context:
        context.prec = 34
        return Decimal(value.numerator) / Decimal(value.denominator)


def seam_sign(longitude, neighbor):
    if neighbor == 0:
        return longitude
    return 180 if neighbor > 0 else -180


def split_line(positions, path):
    if not isinstance(positions, list) or len(positions) < 2:
        raise ValueError(f"{path}: 折线至少需要两个位置")
    for i, point in enumerate(positions):
        if not isinstance(point, list) or len(point) not in (2, 3):
            raise ValueError(f"{path}/{i}: 需要二维或三维位置")
        if len(point) != len(positions[0]) or not all(map(finite_number, point)):
            raise ValueError(f"{path}/{i}: 同一折线需使用维数相同的有限数值")
        if not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90):
            raise ValueError(f"{path}/{i}: 经纬度超出 WGS84 范围")
        for value in point:
            d = Decimal(str(value))
            if len(d.as_tuple().digits) > 1000 or (d and abs(d.adjusted()) > 1000):
                raise ValueError(f"{path}/{i}: 坐标超出 1000 位十进制数值范围")

    # A leading run on the seam belongs to the first departing edge.
    initial = positions[0][0]
    if initial in (-180, 180):
        for i, p in enumerate(positions):
            if p[0] not in (-180, 180):
                initial = seam_sign(positions[i - 1][0], p[0])
                break

    part = [[initial, *positions[0][1:]]]
    parts, cuts = [], []
    for index, (a, b) in enumerate(zip(positions, positions[1:])):
        x, y = a[0], b[0]
        if x in (-180, 180):
            side = part[-1][0]
            if y not in (-180, 180) and seam_sign(x, y) != side:
                other = [-side, *a[1:]]
                cuts.append(dict(path=path, edge=index, fraction=0, depart=part[-1], arrive=other))
                parts.append(part)
                part = [other]
            part.append([part[-1][0], *b[1:]] if y in (-180, 180) else b)
        elif y in (-180, 180):
            part.append([seam_sign(y, x), *b[1:]])
        elif abs(rational(x) - rational(y)) <= 180:
            part.append(b)
        else:
            side = 180 if x > 0 else -180
            before = abs(side - rational(x))
            after = abs(-side - rational(y))
            t = before / (before + after)
            extra = [decimal_number((1 - t) * rational(v) + t * rational(w))
                     for v, w in zip(a[1:], b[1:])]
            depart, arrive = [side, *extra], [-side, *extra]
            cuts.append(dict(path=path, edge=index, fraction=decimal_number(t), depart=depart, arrive=arrive))
            part.append(depart)
            parts.append(part)
            part = [arrive, b]
    parts.append(part)
    return parts, cuts


def line_parts(obj):
    if obj is None:
        return
    if obj["type"] == "Feature":
        yield from line_parts(obj["geometry"])
    elif obj["type"] in ("FeatureCollection", "GeometryCollection"):
        key = "features" if obj["type"] == "FeatureCollection" else "geometries"
        for child in obj[key]:
            yield from line_parts(child)
    else:
        yield from obj["coordinates"]


def circular_bounds(obj):
    # Each already-split continuous part covers its whole longitude interval.
    intervals = []
    south = north = low = high = None
    all_3d = True
    for part in line_parts(obj):
        intervals.append((min(p[0] for p in part), max(p[0] for p in part)))
        for point in part:
            y = point[1]
            south = y if south is None else min(south, y)
            north = y if north is None else max(north, y)
            if len(point) == 3:
                z = point[2]
                low = z if low is None else min(low, z)
                high = z if high is None else max(high, z)
            else:
                all_3d = False
    if not intervals:
        return None
    merged = []
    for left, right in sorted(intervals):
        if merged and left <= merged[-1][1]:
            merged[-1][1] = max(right, merged[-1][1])
        else:
            merged.append([left, right])
    west, east = merged[0][0], merged[-1][1]
    gap = 360 + rational(west) - rational(east)
    for (_, stop), (start, _) in zip(merged, merged[1:]):
        candidate = rational(start) - rational(stop)
        if candidate > gap:
            west, east, gap = start, stop, candidate
    if gap == 360 and west != east:
        west = east = 180
    return [west, south, low, east, north, high] if all_3d else [west, south, east, north]


def convert(document, *, bounds=False):
    cuts = []
    removed_boxes = []
    stats = dict(input_lines=0, output_parts=0)

    def visit(obj, path, allowed):
        if not isinstance(obj, dict) or obj.get("type") not in allowed:
            raise ValueError(f"{path or '/'}: 期待 {', '.join(allowed)}")
        if "crs" in obj:
            raise ValueError(f"{path}/crs: 请先转换为无 CRS 声明的 WGS84 经纬度")
        result = dict(obj)
        if "bbox" in result:
            del result["bbox"]
            removed_boxes.append(path + "/bbox")
        kind = obj["type"]
        if kind in GEOMETRIES and "features" in obj:
            raise ValueError(f"{path}/features: 几何对象不能带要素集合的保留键")
        if kind in ("FeatureCollection", "GeometryCollection"):
            is_feature = kind == "FeatureCollection"
            key = "features" if is_feature else "geometries"
            if not isinstance(obj.get(key), list):
                raise ValueError(f"{path}/{key}: 需要数组")
            result[key] = [visit(child, f"{path}/{key}/{i}", ("Feature",) if is_feature else GEOMETRIES)
                           for i, child in enumerate(obj[key])]
        elif kind == "Feature":
            if "properties" not in obj or (obj["properties"] is not None and not isinstance(obj["properties"], dict)):
                raise ValueError(f"{path}/properties: 需要对象或 null")
            if "id" in obj and not (isinstance(obj["id"], str) or finite_number(obj["id"])):
                raise ValueError(f"{path}/id: 需要字符串或数字")
            if "geometry" not in obj:
                raise ValueError(f"{path}/geometry: 缺少几何")
            if obj["geometry"] is not None:
                result["geometry"] = visit(obj["geometry"], path + "/geometry", GEOMETRIES)
        else:
            coords = obj.get("coordinates")
            if not isinstance(coords, list):
                raise ValueError(f"{path}/coordinates: 需要数组")
            multi = kind == "MultiLineString"
            result["type"] = "MultiLineString"
            result["coordinates"] = []
            for i, line in enumerate(coords if multi else [coords]):
                location = path + "/coordinates" + (f"/{i}" if multi else "")
                pieces, events = split_line(line, location)
                result["coordinates"].extend(pieces)
                stats["input_lines"] += 1
                stats["output_parts"] += len(pieces)
                cuts.extend(events)
        if bounds:
            box = circular_bounds(result)
            if box is not None:
                result["bbox"] = box
        return result

    output = visit(document, "", ("FeatureCollection", "Feature", *GEOMETRIES))
    return output, dict(schema=1, **stats, cut_count=len(cuts), cuts=cuts, removed_bbox=removed_boxes)


GEOMETRIES = ("LineString", "MultiLineString", "GeometryCollection")


def reject_constant(token):
    raise ValueError(f"JSON 不支持 {token}")


def unique_keys(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"JSON 对象有重复键 {k!r}")
        result[k] = v
    return result


def read_json(stream):
    return json.load(stream, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_keys)


def write_json(value, stream, depth=0):
    """Write number literals without converting user metadata through binary64."""
    if isinstance(value, Decimal):
        stream.write(str(value))
    elif isinstance(value, dict):
        pad = "  " * (depth + 1)
        stream.write("{")
        for i, (key, item) in enumerate(value.items()):
            stream.write((",\n" if i else "\n") + pad + json.dumps(key, ensure_ascii=True) + ": ")
            write_json(item, stream, depth + 1)
        stream.write(("\n" + "  " * depth if value else "") + "}")
    elif isinstance(value, list):
        stream.write("[")
        for i, item in enumerate(value):
            if i:
                stream.write(", ")
            write_json(item, stream, depth + 1)
        stream.write("]")
    else:
        stream.write(json.dumps(value, ensure_ascii=True, allow_nan=False))


def save_bundle(output, geometry, report):
    if os.path.lexists(output):
        raise ValueError(f"输出目录已存在: {output}")
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".seam-") as scratch:
        bundle = Path(scratch) / "result"
        bundle.mkdir()
        for name, obj in [("geometry.geojson", geometry), ("cuts.json", report)]:
            with (bundle / name).open("w", encoding="utf-8") as fp:
                write_json(obj, fp)
                fp.write("\n")
        bundle.rename(output)


def main():
    cli = argparse.ArgumentParser(description="按短经差切开跨日界线折线，产生 GeoJSON 与切点报告")
    cli.add_argument("input", help="输入 GeoJSON 路径，- 表示标准输入")
    cli.add_argument("output", type=Path, help="创建新的结果目录，上级目录须存在")
    cli.add_argument("--bbox", action="store_true", help="按切分后的完整线段重算圆周包围框")
    args = cli.parse_args()
    try:
        if args.input == "-":
            document = read_json(sys.stdin.buffer)
        else:
            with open(args.input, encoding="utf-8-sig") as fp:
                document = read_json(fp)
        geom, report = convert(document, bounds=args.bbox)
        save_bundle(args.output, geom, report)
    except (ValueError, OSError, RecursionError) as exc:
        cli.exit(2, f"seam-atlas: {exc}\n")
    print(f"{report['input_lines']} 条输入线 → {report['output_parts']} 个片段，{report['cut_count']} 个切点")


if __name__ == "__main__":
    main()
