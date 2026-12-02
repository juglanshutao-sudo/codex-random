#!/usr/bin/env python3
"""图幅落界：从中心坐标形式的 world file 检查栅格定位。"""
import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

HALF = Fraction(1, 2)
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z")
WGS_XY = {"OGC:CRS84", "EPSG:4326"}


class InputError(ValueError):
    pass


def number(token, *, map_coordinate=False):
    token = token.strip()
    if len(token) > (1024 if map_coordinate else 512) or not NUMBER.fullmatch(token):
        raise InputError(f"需要有限十进制数，收到 {token[:100]!r}")
    try:
        dec = Decimal(token)
    except InvalidOperation as exc:
        raise InputError("无法解析十进制数") from exc
    limit = 400 if map_coordinate else 100
    if abs(dec.as_tuple().exponent) > 2 * limit or abs(dec.adjusted()) > limit:
        raise InputError(f"输入指数超出支持范围（有效量级 10^-{limit} 至 10^{limit}）")
    return Fraction(dec)


def decimal_pair(point):
    """Emit finite decimal map coordinates without binary64 boundary rounding."""
    result = []
    for value in point:
        with localcontext() as context:
            # Inputs are finite decimals; this bounds both integer and fractional digits.
            context.prec = len(str(abs(value.numerator))) + value.denominator.bit_length() + 2
            decimal = Decimal(value.numerator) / Decimal(value.denominator)
            result.append(format(decimal, "f"))
    return result


def gdal_json(image):
    if not image.is_file():
        raise InputError(f"找不到栅格 {image}")
    try:
        proc = subprocess.run(["gdalinfo", "-json", str(image.resolve())],
                              env={**os.environ, "GDAL_PAM_ENABLED": "NO"},
                              text=True, capture_output=True, timeout=45)
    except FileNotFoundError as exc:
        raise InputError("读取栅格尺寸需要 gdalinfo，也可用 --size 宽 高") from exc
    if proc.returncode:
        raise InputError(f"gdalinfo 无法读取 {image}：{proc.stderr.strip()}")
    return json.loads(proc.stdout)


def companion(image):
    stem, suffix = image.stem, image.suffix.lower().lstrip(".")
    endings = {".wld", f".{suffix}w"}
    if suffix:
        endings.add(f".{suffix[0]}{suffix[-1]}w")
    wanted = {(stem + ext).casefold() for ext in endings}
    hits = sorted(path for path in image.parent.iterdir()
                  if path.is_file() and path.name.casefold() in wanted)
    if len(hits) != 1:
        detail = ", ".join(p.name for p in hits) if hits else "未发现"
        raise InputError(f"请用 --world 指定定位文件（{detail}）")
    return hits[0]


@dataclass(frozen=True)
class Grid:
    width: int
    height: int
    a: Fraction
    d: Fraction
    b: Fraction
    e: Fraction
    c: Fraction
    f: Fraction

    @classmethod
    def load(cls, path, size):
        if not all(1 <= value <= 2147483647 for value in size):
            raise InputError("宽、高须在 1 至 2147483647 像元内")
        with path.open("r", encoding="utf-8-sig") as stream:
            data = stream.read(8193)
        lines = data.strip().splitlines()
        if len(data) > 8192 or len(lines) != 6:
            raise InputError("world file 应按 A D B E C F 写六行，每行一个数")
        # C and F are map coordinates. A crop can legitimately translate them
        # beyond the magnitude of any single linear coefficient.
        obj = cls(*size, *(number(line, map_coordinate=i >= 4)
                           for i, line in enumerate(lines)))
        if obj.det == 0:
            raise InputError("仿射矩阵奇异，行、列方向无法区分")
        if obj.condition > 10**12:
            raise InputError("仿射矩阵接近奇异（无穷范数条件数超过 10^12），无法可靠定位")
        # A GIS consumer usually stores coordinates as binary64. Bound the
        # inverse displacement from one ulp on each map axis over the image.
        xs, ys = zip(*obj.corners())
        ux = Fraction(math.ulp(max(abs(float(x)) for x in xs)))
        uy = Fraction(math.ulp(max(abs(float(y)) for y in ys)))
        pixel_error = max(abs(obj.e)*ux + abs(obj.b)*uy,
                          abs(obj.d)*ux + abs(obj.a)*uy) / abs(obj.det)
        if pixel_error >= Fraction(1, 8):
            raise InputError("栅格平移量相对像元过大，双精度地图坐标无法可靠区分相邻格")
        return obj

    @property
    def det(self):
        return self.a*self.e - self.b*self.d

    @property
    def condition(self):
        linear_norm = max(abs(self.a)+abs(self.b), abs(self.d)+abs(self.e))
        adjugate_norm = max(abs(self.e)+abs(self.b), abs(self.d)+abs(self.a))
        return linear_norm * adjugate_norm / abs(self.det)

    def xy(self, col, row):
        return self.c + self.a*col + self.b*row, self.f + self.d*col + self.e*row

    def locate(self, x, y):
        dx, dy = x - self.c, y - self.f
        return ((self.e*dx - self.b*dy)/self.det,
                (self.a*dy - self.d*dx)/self.det)

    def corners(self):
        left, right = -HALF, self.width-HALF
        top, bottom = -HALF, self.height-HALF
        return [self.xy(left, top), self.xy(right, top),
                self.xy(right, bottom), self.xy(left, bottom)]

    def hit(self, col, row):
        # The lower row or right column owns an interior dividing edge.
        i, j = math.floor(col+HALF), math.floor(row+HALF)
        inside = 0 <= i < self.width and 0 <= j < self.height
        return {"center_col_row": [col,row], "inside": inside,
                "cell_col_row": [i,j] if inside else None}

    def inspect(self):
        corners = self.corners()
        xs, ys = zip(*corners)
        x0, y0 = corners[0]
        return {"size": [self.width, self.height],
                "upper_left_center_xy": [self.c, self.f],
                "outer_corners_xy": dict(zip(("UL","UR","LR","LL"),corners)),
                "bounds_xy": [min(xs),min(ys),max(xs),max(ys)],
                "gdal_geotransform": [x0, self.a, self.b, y0, self.d, self.e],
                "cell_area_native_squared": abs(self.det),
                "condition_inf": self.condition,
                "conditioning_warning": self.condition >= 10**8}

    def geojson(self, crs):
        if crs not in WGS_XY:
            raise InputError("GeoJSON 需明确 WGS84 经度、纬度（--crs OGC:CRS84 或 EPSG:4326）；其他坐标系可输出 inspect")
        ring = self.corners()
        if any(abs(x)>180 or abs(y)>90 for x,y in ring):
            raise InputError("外缘超出经纬度范围，需先裁切或重投影")
        if max(x for x,y in ring) - min(x for x,y in ring) > 180:
            raise InputError("大跨度图幅需先分幅，再导出 GeoJSON")
        if self.det < 0:
            ring = [ring[0], *reversed(ring[1:])]
        return {"type": "Feature", "properties": {"width": self.width, "height": self.height},
                "geometry": {"type": "Polygon", "coordinates": [ring + [ring[0]]]}}


def json_number(obj):
    if isinstance(obj, Fraction):
        return obj.numerator if obj.denominator == 1 else float(obj)
    raise TypeError(f"无法输出 {type(obj)!r}")


def cli(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--world", type=Path, help="六行定位文件；与图像同名时自动发现")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--size", nargs=2, type=int, metavar=("宽","高"), help="手动输入栅格尺寸")
    g.add_argument("--image", type=Path, help="使用 GDAL 读取栅格尺寸")
    p.add_argument("--crs", help="地图坐标系；x/y 固定为栅格 GIS 轴序")
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("inspect", help="检查四角、外包框、面积和可逆性")
    for operation, labels, hint in [("pixel", ("列","行"), "像元中心坐标转换为地图点"),
                                    ("locate", ("X","Y"), "地图点反算中心坐标与归属格")]:
        q = sub.add_parser(operation, help=hint)
        # argparse's built-in recognizer misses negative scientific notation.
        q._negative_number_matcher = NUMBER
        q.add_argument("point", nargs=2, metavar="坐标", help="，".join(labels))
    window = sub.add_parser("window", help="为整数像元窗口输出六行 world file")
    window.add_argument("window", type=int, nargs=4, metavar="整数", help="起始列 起始行 窗宽 窗高")
    sub.add_parser("geojson", help="导出 WGS84 图幅外缘")
    args = p.parse_args(argv)
    try:
        if args.image:
            metadata = gdal_json(args.image)
            size = metadata["size"]
            world = args.world or companion(args.image)
        else:
            if not args.world:
                raise InputError("--size 需同时指定 --world")
            size, world = args.size, args.world
        grid = Grid.load(world, size)
        crs = (args.crs or "未指定").upper()
        if args.action == "window":
            col, row, width, height = args.window
            if min(col, row) < 0 or min(width, height) <= 0 or col + width > grid.width or row + height > grid.height:
                raise InputError("窗口必须完整位于源图像内，宽高须为正数")
            origin = grid.xy(col, row)
            for pair in ((grid.a, grid.d), (grid.b, grid.e), origin):
                print(*decimal_pair(pair), sep="\n")
            return 0
        if args.action == "inspect":
            result = grid.inspect()
            result["outer_corners_xy_decimal"] = {k: decimal_pair(v) for k, v in result["outer_corners_xy"].items()}
            result.update({"crs": crs, "axis_order": "x,y", "world_file": str(world)})
            if args.image and "geoTransform" in metadata:
                reference = metadata["geoTransform"]
                deltas = []
                for (i,j), (x,y) in zip(((0,0),(grid.width,0),(grid.width,grid.height),(0,grid.height)),
                                         grid.corners()):
                    rx = reference[0] + i*reference[1] + j*reference[2]
                    ry = reference[3] + i*reference[4] + j*reference[5]
                    deltas.append(math.hypot(float(x)-rx, float(y)-ry))
                result["gdal_effective_max_corner_delta_native"] = max(deltas)
        elif args.action == "geojson":
            result = grid.geojson(crs)
        else:
            point = tuple(number(v, map_coordinate=args.action == "locate") for v in args.point)
            if args.action == "pixel":
                colrow, xy = point, grid.xy(*point)
            else:
                colrow, xy = grid.locate(*point), point
            result = dict(crs=crs, xy=xy, xy_decimal=decimal_pair(xy), **grid.hit(*colrow))
        print(json.dumps(result, default=json_number, allow_nan=False, indent=2, ensure_ascii=False))
    except (InputError, OSError, UnicodeError, subprocess.TimeoutExpired, OverflowError) as exc:
        print(f"图幅落界：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
