from geometry import clearance
cases=[
    ('parallel',[0,10],1,[12j,10+12j],1,10),
    ('circle-line',[5+5j],2,[0,10],1,2),
    ('cross',[0,10+10j],1,[10,10j],1,0),
    ('exact',[5+6j],2,[0,10],1,3),
    ('polyline',[0,5,5+10j],1,[9+6j],1,2),
    ('touch',[0],2,[4],2,0),
]
for name,a,r,b,s,expected in cases:
    gap,p,q=clearance(a,r,b,s)
    assert abs(gap-expected)<1e-9 and abs(abs(q-p)-gap)<1e-9
    print(f'{name:12} expected={expected} observed={gap:g} witness={p},{q}')
