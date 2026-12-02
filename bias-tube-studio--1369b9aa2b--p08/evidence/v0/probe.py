"""Two pressed triangles: clip their actual seam segments, then align the points."""
from math import dist, sqrt
import json

def experiment(side, width, allowance, shift):
    # A has vertical join edge x=0, top y=0; the other triangle has bottom y=S.
    # Clip each triangle with its own vertical stitch line; translate to match endpoints.
    left = [(-allowance, 0), (-allowance, side - allowance)]
    right = [(allowance, allowance), (allowance, side)]
    move = [left[0][j] - right[0][j] for j in (0, 1)]
    assert [right[1][j] + move[j] for j in (0, 1)] == list(left[1])
    # Signed separation of the 45-degree edges after translation.
    width_available = abs(side - (move[1] - move[0])) / sqrt(2)
    n = int(width_available // width)
    top = [(-side + allowance + k * sqrt(2) * width, allowance) for k in range(n+1)]
    bottom = [(p[0]+side-3*allowance, side-2*allowance) for p in top]
    # Pin by translating the far stitch line until boundary 0 meets boundary shift.
    # For negative offsets, align the first in-range pair.
    ri = max(0, -shift)
    li = ri + shift
    delta = [top[li][j]-bottom[ri][j] for j in (0,1)]
    joined = [{i:j for j,p in enumerate(top) if dist(p,[q[k]+delta[k] for k in (0,1)]) < 1e-8} for i,q in enumerate(bottom)]
    return dict(square=side,width=width,allowance=allowance,shift=shift,translation=move,
                complete_rows=n,remnant=round(width_available-n*width,6),
                boundary_pairs={i:j for row in joined for i,j in row.items()},
                span=round(dist(top[0],bottom[0]),6))

if __name__ == "__main__":
    print(json.dumps([experiment(18,2.25,.25,k) for k in (-2,0,1,2)],indent=2))
