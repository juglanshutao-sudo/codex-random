"""Recover the printed net from SVG, then independently fold and match its seams."""
from collections import Counter, defaultdict
import unittest
import xml.etree.ElementTree as ET
from foundry import audit
from printing import sheets
from test_packet import HERE


def neg(v):
    return tuple(-x for x in v)


class Paper(unittest.TestCase):
    def test_cube_geometry_from_actual_svg(self):
        root=ET.parse(HERE/"proof/table-kit/sheet-1.svg").getroot()
        elems=list(root.iter())
        def role(tag):
            return [e for e in elems if e.get("class")==tag]
        def point_list(e):
            return [tuple(map(float,v.split(','))) for v in e.get("points").split()]
        self.assertEqual(point_list(role("scale")[0]),[(16,278),(66,278)])
        hinges = [point_list(e) for e in role("face-fold")]
        self.assertEqual(len(hinges),5)
        size=27
        corners=[(float(e.get("x"))-2,float(e.get("y"))-19) for e in role("face-value")]
        ox,oy = min(x for x,y in corners),min(y for x,y in corners)
        cells = {(round((x-ox)/size),round((y-oy)/size)) for x,y in corners}
        start=min(cells)
        orientations={start:((0,0,1),(1,0,0),(0,1,0))}
        todo=[start]
        boundaries={}
        while todo:
            x,y=todo.pop()
            n,u,v=orientations[(x,y)]
            dirs=[((0,-1),(neg(v),u,n),neg(v),u),((1,0),(u,neg(n),v),u,v),
                  ((0,1),(v,u,neg(n)),v,u),((-1,0),(neg(u),n,v),neg(u),v)]
            for (dx,dy),new,across,along in dirs:
                adj=(x+dx,y+dy)
                if adj in cells:
                    if adj not in orientations:
                        orientations[adj]=new
                        todo.append(adj)
                    else:
                        self.assertEqual(orientations[adj],new)
                    continue
                pts=frozenset(tuple(c+a+sg*b for c,a,b in zip(n,across,along)) for sg in (-1,1))
                midpoint=(ox+(x+.5+.5*dx)*size,oy+(y+.5+.5*dy)*size)
                boundaries[midpoint]=pts
        self.assertEqual(len({basis[0] for basis in orientations.values()}),6)
        def nearest(x,y):
            return min(boundaries,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)
        folded=defaultdict(list)
        for label in role("seam"):
            midpoint=nearest(float(label.get("x")),float(label.get("y")))
            folded[label.text].append(boundaries[midpoint])
        folds=Counter()
        for e in role("tab-fold"):
            (x,y),(xx,yy)=point_list(e)
            folds[boundaries[nearest((x+xx)/2,(y+yy)/2)]]+=1
        self.assertEqual(len(folded),7)
        for pair in folded.values():
            self.assertEqual(len(pair),2)
            self.assertEqual(pair[0],pair[1])
            self.assertEqual(folds[pair[0]],1)
        for e in elems:
            if e.get("points"):
                for x,y in point_list(e):
                    self.assertTrue(5<=x<=205 and 5<=y<=292,(x,y))

    def test_maximum_token_sheet_and_constant_reroll(self):
        ds={"A":[-999]*20, "B":[-999]*2}
        spec={"sizes":{n:len(d) for n,d in ds.items()},"edges":[["A","B"]],
              "inventory":ds["A"]+ds["B"],"rule":"reroll"}
        audited=audit(spec,ds)
        self.assertFalse(audited["target_met"])
        self.assertTrue(all(r["decisive_win"] is None for r in audited["matrix"]))
        sheet=ET.fromstring(sheets(spec,ds,audited)[0].svg())
        boxes=[e for e in sheet.iter() if e.get("class")=="tile-cut"]
        self.assertEqual(len(boxes),20)
        for e in boxes:
            pts=[tuple(map(float,s.split(','))) for s in e.get("points").split()]
            self.assertEqual(max(x for x,y in pts)-min(x for x,y in pts),20)
            self.assertEqual(max(y for x,y in pts)-min(y for x,y in pts),20)

    def test_long_die_name_fits_below_top_seam(self):
        ds={"WWWWWWWWWWWWWWWW":[-999]*6,"YY":[-999]*6}
        spec={"sizes":{n:6 for n in ds},"inventory":[-999]*12,"edges":[list(ds)],"rule":"majority"}
        svg=ET.fromstring(sheets(spec,ds,audit(spec,ds))[0].svg())
        marks=[e.text for e in svg.iter() if e.get("class")=="face-index"]
        self.assertEqual(marks,[f'D1-{i:02}' for i in range(1,7)])
