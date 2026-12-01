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
        self.edge_indices = []
        self.distances = [0.0]
        for i,(a,b) in enumerate(zip(self.points,self.points[1:]),1):
            edge = Arc(a,b,f"{label} edge {i}")
            if edge.length:
                self.arcs.append(edge)
                self.edge_indices.append(i)
                self.distances.append(self.distances[-1]+edge.length)

    @property
    def length(self):
        return self.distances[-1]

    def locate(self, d):
        """Return point and 1-based original GPX vertex references."""
        if d == 0:
            return self.points[0], 1, 1, 0.0
        if d == self.length:
            n = len(self.points)
            return self.points[-1], n, n, 0.0
        j = bisect_left(self.distances, d)
        # A computed grid multiple may differ from a vertex by a few nanometres.
        for k in (j, j-1):
            if abs(self.distances[k] - d) <= max(1e-8, 8*math.ulp(d)):
                n = self.edge_indices[k-1]+1 if k else 1
                return self.points[n-1], n, n, 0.0
        edge = self.arcs[j-1]
        n = self.edge_indices[j-1]
        along = d-self.distances[j-1]
        return edge.at(along), n, n+1, along/edge.length


def grid_marks(start, length, spacing, offset, grid_only):
    end = start + length
    tolerance = min(spacing/1000, max(1e-8, 8*math.ulp(end)))
    first = max(0, math.ceil((start-offset-tolerance)/spacing))
    last = math.floor((end-offset+tolerance)/spacing)
    if last-first+1 > MAX_STATIONS:
        raise ValueError("桩数超过 250000，请增大间距")
    marks = {} if grid_only else {0.0: False, length: False}
    for index in range(first,last+1):
        local = offset + index*spacing - start
        if abs(local) <= tolerance:
            local = 0.0
        elif abs(local-length) <= tolerance:
            local = length
        marks[local] = True
    return sorted(marks.items())


FIELDS = ["id","track","segment","segment_m","track_m","boundary","on_grid","lat","lon",
          "source_from","source_to","fraction"]


def stations(root, spacing, mode, offset, grid_only):
    rows, new_waypoints = [], []
    found_segment = False
    used_names = {p.findtext(TAG+"name") for p in root.findall(TAG+"wpt")}
    bounds = root.find(TAG+"metadata/"+TAG+"bounds")
    for ti, track in enumerate(root.findall(TAG+"trk"),1):
        track_m = 0.0
        for si, seg in enumerate(track.findall(TAG+"trkseg"),1):
            shape = Segment(seg.findall(TAG+"trkpt"), f"track {ti} segment {si}")
            if not shape.points:
                continue
            found_segment = True
            start = track_m if mode == "cumulative" else 0
            for local, regular in grid_marks(start,shape.length,spacing,offset,grid_only):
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
                pt, left, right, fraction = shape.locate(local)
                lat = f"{pt.lat:.9f}"
                lon = f"{pt.lon:.9f}"
                if lon == "180.000000000":
                    lon = "-180.000000000"
                base_id = f"T{ti}-S{si}-{len(rows)+1:04d}"
                station_id = base_id
                suffix = 1
                while station_id in used_names:
                    suffix += 1
                    station_id = f"{base_id}~{suffix}"
                used_names.add(station_id)
                if bounds is not None:
                    for axis, coord in (("lat",lat),("lon",lon)):
                        for prefix, op in (("min",min),("max",max)):
                            key = prefix+axis
                            old = float(bounds.get(key, "nan"))
                            if not math.isfinite(old):
                                raise ValueError(f"无效的 metadata/bounds {key}")
                            if op(old,float(coord)) != old:
                                bounds.set(key,coord)
                row = dict(zip(FIELDS,(station_id,ti,si,f"{local:.6f}",f"{track_m+local:.6f}",
                                       boundary, int(regular), lat, lon, left, right, f"{fraction:.12f}")))
                rows.append(row)
                point = ET.Element(TAG+"wpt", lat=lat, lon=lon)
                ET.SubElement(point,TAG+"name").text = station_id
                ET.SubElement(point,TAG+"desc").text = f"Track {ti} · segment {si} · {local:.3f} m · track {track_m+local:.3f} m"
                new_waypoints.append(point)
            track_m += shape.length
    if not found_segment:
        raise ValueError("未找到有点的 trk/trkseg 轨迹段")
    index = next((i for i,e in enumerate(root) if e.tag not in (TAG+"metadata",TAG+"wpt")),len(root))
    root[index:index] = new_waypoints
    return rows


def export(source, out, spacing, mode, offset, grid_only):
    if not math.isfinite(spacing) or spacing < .001:
        raise ValueError("间距须为至少 0.001 米的有限值")
    if not math.isfinite(offset) or not 0 <= offset < spacing:
        raise ValueError("偏移须满足 0 ≤ offset < spacing")
    if out.exists():
        raise ValueError(f"输出目录已存在: {out}")
    tree = ET.parse(source)
    root = tree.getroot()
    if root.tag != TAG+"gpx" or root.get("version") != "1.1":
        raise ValueError("输入须为带标准命名空间的 GPX 1.1")
    rows = stations(root, spacing, mode, offset, grid_only)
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
    parser.add_argument("--offset",type=float,default=0,help="第一个网格桩距起算点的米数")
    parser.add_argument("--grid-only",action="store_true",help="只列等距网格桩，略去网格以外的段端点")
    parser.add_argument("--out",type=Path,required=True,help="要创建的结果目录")
    parser.add_argument("--mode",choices=("segment","cumulative"),default="segment",help="分段起算或同轨累计")
    args = parser.parse_args()
    try:
        count = export(args.input,args.out,args.spacing,args.mode,args.offset,args.grid_only)
    except (ValueError, OSError, ET.ParseError) as error:
        parser.exit(2, f"trail-stations: {error}\n")
    print(f"{count} 个桩位 → {args.out}/stations.gpx + stations.csv")


if __name__ == "__main__":
    main()
