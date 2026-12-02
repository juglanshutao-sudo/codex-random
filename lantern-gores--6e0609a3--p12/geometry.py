"""Millimetre geometry for a reusable, one-sided paper globe gore."""
from dataclasses import dataclass
import math

PAD = 2.0
PAPERS = {"A4": (210.0, 297.0), "Letter": (215.9, 279.4)}


@dataclass(frozen=True)
class Job:
    diameter: float = 300
    gores: int = 8
    tab: float = 6
    paper: str = "A4"
    margin: float = 12
    overlap: float = 12

    def __post_init__(self):
        limits = (("diameter", 40, 1600), ("gores", 4, 36), ("tab", 1, 18),
                  ("margin", 5, 32), ("overlap", 8, 35))
        for field, low, high in limits:
            value = getattr(self, field)
            if not low <= value <= high:
                raise ValueError(f"{field} must be within {low}..{high}")
        if not isinstance(self.gores, int) or self.paper not in PAPERS:
            raise ValueError("gores must be an integer and paper A4 or Letter")
        if self.width(self.length/2) < 6:
            raise ValueError("panel is under 6 mm wide; increase diameter or reduce gores")

    @property
    def radius(self):
        return self.diameter / 2

    @property
    def length(self):
        return math.pi * self.radius

    def width(self, y):
        if y <= 0 or y >= self.length:
            return 0.0
        return 2 * math.pi * self.radius / self.gores * math.sin(y / self.radius)


@dataclass
class Stroke:
    kind: str
    points: list


def interval(low, high, step=0.9):
    count = max(1, math.ceil((high-low)/step))
    return [low + (high-low)*i/count for i in range(count+1)]


def outline(job):
    """Build one closed continuous cut with flaps only on its east edge."""
    length = job.length
    band_count = max(3, math.ceil(length / max(24, 4.5*job.tab)))
    pitch = length / band_count
    x0 = PAD + job.width(length/2)/2
    def edge(y, depth=0):
        slope = math.pi / job.gores * math.cos(y/job.radius)
        norm = math.hypot(1, slope)
        return x0 + job.width(y)/2 + depth/norm, PAD + y - depth*slope/norm

    right = [edge(0)]
    folds = []
    flaps = []
    for i in range(band_count):
        start = (i+0.11)*pitch
        end = (i+0.89)*pitch
        ramp = (end-start)*0.26
        # Cap narrow-tip depth to keep flaps under the neighbouring panel.
        max_slope = math.pi / job.gores
        depth = min(job.tab, ramp*0.92*math.hypot(1,max_slope)/max_slope,
                    job.width(start)*0.42, job.width(end)*0.42)
        for a, b, h0, h1 in [(start, start+ramp, 0, depth),
                              (start+ramp, end-ramp, depth, depth),
                              (end-ramp, end, depth, 0)]:
            for y in interval(a,b):
                h = h0+(h1-h0)*(y-a)/(b-a)
                if (pt := edge(y,h)) != right[-1]:
                    right.append(pt)
        folds.append(Stroke("fold", [edge(y) for y in interval(start,end)]))
        flaps.append({"start_from_north_mm":start, "end_from_north_mm":end, "depth_mm":depth})
        if i+1 < band_count:
            right.extend(edge(y) for y in interval(end,(i+1.11)*pitch)[1:-1])
    right.append(edge(length))
    left = [(x0-job.width(y)/2, PAD+y) for y in reversed(interval(0,length))]
    shape = [Stroke("cut", right + left[1:]), *folds, Stroke("axis", [(x0,PAD),(x0,PAD+length)])]
    pairs = []
    for number, fraction in enumerate((0.25,0.5,0.75),1):
        y0 = length*fraction
        dy = min(2.4, length*0.009)
        for k in range(number):
            y = y0 + (k-(number-1)/2)*dy
            half = job.width(y)/2
            tick = min(3.5, half*0.42)
            for sign in (-1,1):
                shape.append(Stroke("notch", [(x0+sign*half, PAD+y), (x0+sign*(half-tick),PAD+y)]))
            pairs.append({"group": number, "y_from_north_mm": y, "left_x_mm":x0-half, "right_x_mm":x0+half})
    end_x = max(x for x,y in right)+PAD
    return shape, (end_x,length+2*PAD), x0, pairs, flaps


def axis_origins(span, window, overlap):
    # Centre the artwork in the complete grid, retaining the specified overlap.
    step = window - overlap
    count = max(1, math.ceil((span-window)/step)+1)
    start = (span - (window+(count-1)*step))/2
    return [start+i*step for i in range(count)]


def layouts(job, art):
    w,h = PAPERS[job.paper]
    left,top = job.margin,job.margin+14
    size = (w-2*job.margin, h-2*job.margin-29)
    xs = axis_origins(art[0],size[0],job.overlap)
    ys = axis_origins(art[1],size[1],job.overlap)
    tiles = [{"id": f"R{r+1}C{c+1}", "row":r+1, "column":c+1,
              "trim_edges":[edge for edge, needed in (("top",r>0),("left",c>0)) if needed],
              "origin_master_mm":(x,y), "page_frame_mm":(left,top,*size)}
             for r,y in enumerate(ys) for c,x in enumerate(xs)]
    marks = []
    for x in xs[1:]:
        for y in ys:
            marks.extend((x+job.overlap/2, y+size[1]*f) for f in (0.23,0.77))
    for y in ys[1:]:
        for x in xs:
            marks.extend((x+size[0]*f, y+job.overlap/2) for f in (0.23,0.77))
    return tiles, marks


def measures(job):
    length = job.length
    ys = interval(0,length,0.4)
    half = [job.width(y)/2 for y in ys]
    area = sum((half[i]+half[i+1])*(ys[i+1]-ys[i]) for i in range(len(ys)-1))
    edge = sum(math.hypot(half[i+1]-half[i],ys[i+1]-ys[i]) for i in range(len(ys)-1))
    return {"centre_mm":length, "equator_mm":job.width(length/2), "plane_seam_mm":edge,
            "seam_excess_percent":100*(edge/length-1), "finished_panel_area_mm2":area,
            "sphere_area_mm2":4*math.pi*job.radius**2, "nominal_total_area_mm2":area*job.gores,
            "max_meridional_edge_scale":math.hypot(1,math.pi/job.gores)}
