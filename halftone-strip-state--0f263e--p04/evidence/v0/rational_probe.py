# Small, independent reference to check whether one missing row can matter.
from fractions import Fraction as F

def dots(w,h,gray,split):
    a=[[gray]*w for _ in range(h)]
    lines=[]
    for y in range(h):
        if y==split:
            a[y]=[gray]*w
        direction=1 if y%2==0 else -1
        row=[None]*w
        for x in (range(w) if direction==1 else reversed(range(w))):
            q=int(a[y][x]>=F(1,2)); row[x]=q; z=(a[y][x]-q)/16
            for dx,dy,n in [(direction,0,7),(-direction,1,3),(0,1,5),(direction,1,1)]:
                if 0<=x+dx<w and y+dy<h:
                    a[y+dy][x+dx]+=z*n
        lines.append(''.join(map(str,row)))
    return lines

for level in [F(0),F(1,4),F(1,2),F(1)]:
    full=dots(7,6,level,-1); reset=dots(7,6,level,3)
    print(level,full,reset)
