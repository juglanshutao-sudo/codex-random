"""Independent geometry reader: no imports from the layout engine.

Adjacent printed ticks calibrate each segment in its scale's natural coordinate.
No scale factor, middle fraction, analytic inverse or layout origin is imported.
"""
from bisect import bisect_left
import math
import re
from itertools import product
import xml.etree.ElementTree as ET

N = "{http://www.w3.org/2000/svg}"


class Ruler:
    def __init__(self, group):
        if group is None:
            raise ValueError("missing scale group")
        self.kind = group.get("data-kind")
        if self.kind not in ("log", "affine", "identity", "reciprocal"):
            raise ValueError("unknown scale family")
        # Only the displayed major numerals are read. A short mark is decoded
        # by counting equal numerical subdivisions between two labelled ticks.
        # data-value is an authoring aid; it does not calibrate the verifier.
        children=list(group)
        points=[]
        for index,node in enumerate(children):
            if node.tag!=N+"line" or "data-labeled" not in node.attrib:
                continue
            try:
                x, y, end_y=(float(node.attrib[k]) for k in ("x1","y1","y2"))
                if y != end_y:
                    raise ValueError("tick mark must be horizontal")
                mark=None
                if node.get("data-labeled")=="1":
                    label=children[index+1]
                    if label.tag != N+"text":
                        raise ValueError("missing printed tick numeral")
                    mark=float(label.text)
            except (IndexError,KeyError,TypeError) as err:
                raise ValueError("invalid printed tick") from err
            points.append([y,x,mark])
        points.sort(key=lambda point: point[0])
        labelled=[i for i,p in enumerate(points) if p[2] is not None]
        if len(labelled)<2 or labelled[0]!=0 or labelled[-1]!=len(points)-1:
            raise ValueError("scale must end in labelled ticks")
        for i,j in zip(labelled,labelled[1:]):
            lo,hi=points[i][2],points[j][2]
            for k in range(i+1,j):
                points[k][2]=lo+(hi-lo)*(k-i)/(j-i)
        ticks=[(v,y,x) for y,x,v in points]
        self.rows = sorted(ticks)
        if len(self.rows)<2 or not all(math.isfinite(n) for row in self.rows for n in row):
            raise ValueError("scale needs at least two finite tick marks")
        self.x = self.rows[0][2]
        if any(x != self.x for _,_,x in self.rows):
            raise ValueError("tick marks do not form a vertical scale")
        self.values = [v for v,_,_ in self.rows]
        self.by_y = sorted((y,v) for v,y,_ in self.rows)
        self.ys = [y for y,_ in self.by_y]
        yy=[y for _,y,_ in self.rows]
        if len(set(self.values))!=len(self.rows) or not (
            all(p<q for p,q in zip(yy,yy[1:])) or all(p>q for p,q in zip(yy,yy[1:]))
        ):
            raise ValueError("scale must be strictly monotone")

    def coord(self, v):
        if self.kind == "log":
            return math.log(v)
        if self.kind == "reciprocal":
            return 1/v
        return v

    def y(self, v):
        if not self.values[0] <= v <= self.values[-1]:
            raise ValueError("contact outside input scale")
        i = max(1,bisect_left(self.values,v))
        a, p, _ = self.rows[i-1]
        b, q, _ = self.rows[i]
        return p+(q-p)*(self.coord(v)-self.coord(a))/(self.coord(b)-self.coord(a))

    def value(self, y):
        # The eight decimal places in the exporter imply at most 1e-8 mm
        # disagreement at a coinciding endpoint between two serialized axes.
        if y < self.ys[0]-1e-8 or y > self.ys[-1]+1e-8:
            return None
        if y <= self.ys[0]:
            return self.by_y[0][1]
        if y >= self.ys[-1]:
            return self.by_y[-1][1]
        i = bisect_left(self.ys,y)
        p, a = self.by_y[i-1]
        q, b = self.by_y[i]
        goal = self.coord(a)+(self.coord(b)-self.coord(a))*(y-p)/(q-p)
        lo, hi = sorted((a,b))
        ascending = self.coord(lo)<self.coord(hi)
        for _ in range(58):
            mid = (lo+hi)/2
            if (self.coord(mid)<goal) == ascending:
                lo = mid
            else:
                hi = mid
        return (lo+hi)/2


def visible_rulers(root):
    """Check the supported static SVG subset before decoding its ink."""
    parents={child:parent for parent in root.iter() for child in parent}
    allowed={N+t for t in ("svg","g","title","desc","rect","line","text","circle")}
    for node in root.iter():
        if node.tag not in allowed or any(k in node.attrib for k in (
            "class","style","transform","filter","mask","clip-path"
        )):
            raise ValueError("unsupported SVG styling, transform, or element; use the static plate")
    groups={}
    for role in "ABC":
        found=root.findall(f".//{N}g[@id='ruler-{role}']")
        if len(found)!=1:
            raise ValueError(f"expected one visible ruler {role}")
        group=found[0]
        nodes=list(group.iter())
        parent=group
        while parent in parents:
            parent=parents[parent]
            nodes.append(parent)
        for node in nodes:
            if node.get("display","inline")!="inline" or node.get("visibility","visible")!="visible":
                raise ValueError(f"ruler {role} has hidden marks or layer")
            for prop in ("opacity","stroke-opacity","fill-opacity"):
                if float(node.get(prop,"1"))!=1:
                    raise ValueError(f"ruler {role} uses unsupported transparency")
            if node.tag==N+"line":
                if float(node.get("stroke-width","0"))<=0 or node.get("stroke") not in ("#202925","#13594c"):
                    raise ValueError(f"ruler {role} has an unprinted or unsupported stroke")
            elif node.tag==N+"text":
                if float(node.get("font-size","0"))<=0 or node.get("fill") not in ("#202925","#13594c"):
                    raise ValueError(f"ruler {role} has an unprinted or unsupported numeral")
        groups[role]=group
    return groups


class Plate:
    def __init__(self, path):
        try:
            document=ET.iterparse(path,events=("end","pi"))
            for event,_ in document:
                if event=="pi":
                    raise ValueError("unsupported SVG processing instruction or stylesheet")
            root=document.root
        except ET.ParseError as err:
            raise ValueError("invalid SVG XML") from err
        if root.tag != N+"svg" or any("transform" in el.attrib for el in root.iter()):
            raise ValueError("expected an untransformed Line of Three SVG")
        dims=[]
        for key in ("width","height"):
            match=re.fullmatch(r"(\d+(?:\.\d+)?)mm",root.get(key,""))
            if not match:
                raise ValueError("plate requires explicit paper dimensions in millimetres")
            dims.append(float(match.group(1)))
        try:
            box=[float(v) for v in root.get("viewBox","").split()]
        except ValueError as err:
            raise ValueError("invalid paper viewBox") from err
        if box!=[0,0,*dims] or min(dims)<=0 or any(node is not root for node in root.iter(N+"svg")):
            raise ValueError("reading requires one viewport with one user unit per millimetre")
        self.rulers = {r:Ruler(group) for r,group in visible_rulers(root).items()}
        if not self.rulers["A"].x < self.rulers["C"].x < self.rulers["B"].x:
            raise ValueError("middle axis must be between outside axes")
        self.err = [float(root.get("data-error-"+r,"nan")) for r in "ab"]
        if not all(math.isfinite(e) and e>=0 for e in self.err):
            raise ValueError("invalid SVG contact allowance")

    def read(self, a, b):
        left, right, center = (self.rulers[k] for k in "ABC")
        ya, yb = left.y(a), right.y(b)
        def cross(p, q):
            return p+(q-p)*(center.x-left.x)/(right.x-left.x)
        y = cross(ya,yb)
        corners = [cross(ya+s*self.err[0],yb+t*self.err[1]) for s,t in product((-1,1),repeat=2)]
        lo, hi = min(corners), max(corners)
        floor, ceil = center.ys[0], center.ys[-1]
        clip_lo, clip_hi = max(floor,lo), min(ceil,hi)
        interval = None
        if clip_lo <= clip_hi+1e-8:
            interval = sorted([center.value(clip_lo),center.value(clip_hi)])
        value = center.value(y)
        status = "outside" if value is None else "edge" if lo<floor-1e-8 or hi>ceil+1e-8 else "inside"
        return dict(a=a,b=b,contact_y_mm=[ya,yb],cross_y_mm=y,read=value,status=status,
                    corner_y_mm=corners,on_scale_interval=interval)

