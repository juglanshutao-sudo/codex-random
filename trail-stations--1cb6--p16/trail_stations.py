#!/usr/bin/env python3
"""沿 GPX 1.1 轨迹段按米设站，并生成航点与里程清单。"""
import argparse
from bisect import bisect_left
import csv
from dataclasses import dataclass
import math
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

RADIUS = 6371008.8
GPX = "http://www.topografix.com/GPX/1/1"
MAX_STATIONS = 250000
ET.register_namespace("", GPX)
TAG = "{"+GPX+"}"


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


@dataclass(frozen=True)
class Point:
    lat: float
    lon: float

    def xyz(self):
        lat, lon = map(math.radians, (self.lat,self.lon))
        return (math.cos(lat)*math.cos(lon), math.cos(lat)*math.sin(lon), math.sin(lat))


class Arc:
    def __init__(self, a, b, label):
        self.start, self.end = a, b
        self.axis = a.xyz()
        other = b.xyz()
        normal = cross(self.axis, other)
        sine = math.hypot(*normal)
        cosine = sum(x*y for x,y in zip(self.axis, other))
        if cosine < 0 and sine < 1e-12:
            raise ValueError(f"{label}: 对跖点无法唯一确定短弧，请补充中间轨迹点")
        angle = math.atan2(sine, cosine)
        self.length = 0.0 if angle < 1e-15 else angle*RADIUS
        if self.length:
            self.tangent = cross(tuple(v/sine for v in normal), self.axis)

    def at(self, metres):
        if metres <= 0:
            return self.start
        if metres >= self.length:
            return self.end
        angle = metres/RADIUS
        v = tuple(x*math.cos(angle) + y*math.sin(angle) for x,y in zip(self.axis, self.tangent))
        return Point(math.degrees(math.atan2(v[2], math.hypot(*v[:2]))),
                     math.degrees(math.atan2(v[1],v[0])))


def read_point(element, label):
    try:
        pt = Point(float(element.attrib["lat"]), float(element.attrib["lon"]))
    except (KeyError, ValueError):
        raise ValueError(f"{label}: 缺少有效经纬度") from None
    if not (-90 <= pt.lat <= 90 and -180 <= pt.lon < 180):
        raise ValueError(f"{label}: 经纬度超出 GPX 1.1 范围")
    return pt


class Segment:
    def __init__(self, nodes, label):
        self.points = [read_point(p, f"{label} point {i}") for i,p in enumerate(nodes,1)]
        self.arcs = []
        self.distances = [0.0]
        for i,(a,b) in enumerate(zip(self.points,self.points[1:]),1):
            edge = Arc(a,b,f"{label} edge {i}")
            if edge.length:
                self.arcs.append(edge)
                self.distances.append(self.distances[-1]+edge.length)

    @property
    def length(self):
        return self.distances[-1]

    def point(self, d):
        if d == 0:
            return self.points[0]
        if d == self.length:
            return self.points[-1]
        i = max(0, bisect_left(self.distances,d)-1)
        return self.arcs[i].at(d - self.distances[i])


def grid_marks(start, length, spacing):
    end = start + length
    tolerance = max(1e-8, 8*math.ulp(max(end,spacing)))
    # Tolerance is for computed track length, never for the spacing scale itself.
    tolerance = min(tolerance, spacing/1000, max(1e-8,8*math.ulp(end)))
    first = max(0, math.ceil((start-tolerance)/spacing))
    last = math.floor((end+tolerance)/spacing)
    if last-first+1 > MAX_STATIONS:
        raise ValueError("桩数超过 250000，请增大间距")
    marks = {0.0: False, length: False}
    for index in range(first,last+1):
        local = index*spacing - start
        if abs(local) <= tolerance:
            local = 0.0
        elif abs(local-length) <= tolerance:
            local = length
        marks[local] = True
    return sorted(marks.items())


FIELDS = ["id","track","segment","segment_m","track_m","boundary","on_grid","lat","lon"]


def stations(root, spacing, mode):
    rows, new_waypoints = [], []
    for ti, track in enumerate(root.findall(TAG+"trk"),1):
        track_m = 0.0
        for si, seg in enumerate(track.findall(TAG+"trkseg"),1):
            shape = Segment(seg.findall(TAG+"trkpt"), f"track {ti} segment {si}")
            if not shape.points:
                continue
            start = track_m if mode == "cumulative" else 0
            for local, regular in grid_marks(start,shape.length,spacing):
                if len(rows) >= MAX_STATIONS:
                    raise ValueError("桩数超过 250000，请增大间距")
                if shape.length == 0:
                    boundary = "both"
                elif local == 0:
                    boundary = "start"
                elif local == shape.length:
                    boundary = "end"
                else:
                    boundary = ""
                pt = shape.point(local)
                lat = f"{pt.lat:.9f}"
                lon = f"{pt.lon:.9f}"
                if lon == "180.000000000":
                    lon = "-180.000000000"
                station_id = f"T{ti}-S{si}-{len(rows)+1:04d}"
                row = dict(zip(FIELDS,(station_id,ti,si,f"{local:.6f}",f"{track_m+local:.6f}",
                                       boundary, int(regular), lat, lon)))
                rows.append(row)
                point = ET.Element(TAG+"wpt", lat=lat, lon=lon)
                ET.SubElement(point,TAG+"name").text = station_id
                ET.SubElement(point,TAG+"desc").text = f"Track {ti} · segment {si} · {local:.3f} m · track {track_m+local:.3f} m"
                new_waypoints.append(point)
            track_m += shape.length
    if not rows:
        raise ValueError("未找到有点的 trk/trkseg 轨迹段")
    index = next((i for i,e in enumerate(root) if e.tag not in (TAG+"metadata",TAG+"wpt")),len(root))
    root[index:index] = new_waypoints
    return rows


def export(source, out, spacing, mode):
    if not math.isfinite(spacing) or spacing < .001:
        raise ValueError("间距须为至少 0.001 米的有限值")
    if out.exists():
        raise ValueError(f"输出目录已存在: {out}")
    tree = ET.parse(source)
    root = tree.getroot()
    if root.tag != TAG+"gpx" or root.get("version") != "1.1":
        raise ValueError("输入须为带标准命名空间的 GPX 1.1")
    rows = stations(root, spacing, mode)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/"bundle"
        stage.mkdir()
        tree.write(stage/"stations.gpx",encoding="utf-8",xml_declaration=True)
        with (stage/"stations.csv").open("w",encoding="utf-8",newline="") as stream:
            writer = csv.DictWriter(stream,fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        stage.rename(out)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="输入 GPX 1.1 文件")
    parser.add_argument("--spacing",type=float,required=True,help="桩距（米）")
    parser.add_argument("--out",type=Path,required=True,help="要创建的结果目录")
    parser.add_argument("--mode",choices=("segment","cumulative"),default="segment",help="分段起算或同轨累计")
    args = parser.parse_args()
    try:
        count = export(args.input,args.out,args.spacing,args.mode)
    except (ValueError, OSError, ET.ParseError) as error:
        parser.exit(2, f"trail-stations: {error}\n")
    print(f"{count} 个桩位 → {args.out}/stations.gpx + stations.csv")


if __name__ == "__main__":
    main()
