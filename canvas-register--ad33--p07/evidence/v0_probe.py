"""Independent occupancy experiment: crop and downsample explicit masks, then turn rows."""
import json


def experiment(name, source, crop, stride, turn):
    x, y, w, h = source
    cx, cy, cw, ch = crop
    mask = [[any(x <= sx < x+w and y <= sy < y+h
                 for sy in range(cy+dy, cy+dy+stride)
                 for sx in range(cx+dx, cx+dx+stride))
             for dx in range(0,cw,stride)] for dy in range(0,ch,stride)]
    for _ in range(turn // 90):
        mask = list(zip(*mask[::-1]))
    points = [(u,v) for v,row in enumerate(mask) for u,on in enumerate(row) if on]
    result = None
    if points:
        xs,ys = zip(*points)
        result = [min(xs),min(ys),max(xs)-min(xs)+1,max(ys)-min(ys)+1]
    return dict(case=name,source=source,crop=crop,scale=1/stride,clockwise=turn,
                lit_pixels=len(points),bbox=result)


if __name__ == '__main__':
    results = [experiment(name,box,[100,50,400,300],2,90) for name,box in [
        ('reference',[140,80,60,20]), ('partial',[90,60,40,20]),
        ('outside',[10,10,20,10])]]
    results.append(experiment('identity',[7,3,13,9],[0,0,30,20],1,0))
    assert [r['bbox'] for r in results] == [[125,20,10,30],[135,0,10,15],None,[7,3,13,9]]
    print(json.dumps(results,indent=2))
