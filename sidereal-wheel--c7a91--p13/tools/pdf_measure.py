import math
import fitz


def measure(path):
    pdf=fitz.open(path)
    assert len(pdf)==2
    measurements=[]
    for p in pdf:
        # Use actual PDF vector strokes, not source metadata, to find registration marks.
        target=(105*72/25.4,137*72/25.4)
        crosses=[];bars=[]
        for path in p.get_drawings():
            for item in path["items"]:
                if item[0]!="l": continue
                a,b=item[1],item[2]
                mx,my=(a.x+b.x)/2,(a.y+b.y)/2
                if abs(mx-target[0])<1 and abs(my-target[1])<1 and abs(math.dist(a,b)-2.95*72/25.4)<.2:
                    crosses.append((mx,my))
                if abs(my-268.5*72/25.4)<1 and abs(math.dist(a,b)-50*72/25.4)<1:
                    bars.append(math.dist(a,b)*25.4/72)
        assert len(crosses)>=2 and len(bars)==1,(crosses,bars)
        measurements.append({"widthMm":p.rect.width*25.4/72,"heightMm":p.rect.height*25.4/72,"pivotMm":[v*25.4/72 for v in crosses[0]],"calibrationBarMm":bars[0]})
    offset=math.dist(measurements[0]["pivotMm"],measurements[1]["pivotMm"])
    assert offset<.02 and all(abs(m["calibrationBarMm"]-50)<.1 for m in measurements)
    return {"pages":measurements,"pivotOffsetMm":offset}
