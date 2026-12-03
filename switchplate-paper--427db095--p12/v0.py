from geometry import rectangle, rotate, classify
for delta, expected in [(0.001,'separate'),(0,'touch'),(-0.001,'overlap')]:
    a = rectangle(0,0,14,14,45)
    dx,dy = rotate(14+delta,0,45)
    b = rectangle(dx,dy,14,14,45)
    aabb = all(min(max(p[i] for p in a), max(p[i] for p in b)) >
               max(min(p[i] for p in a), min(p[i] for p in b)) for i in (0,1))
    result = classify(a,b)
    print(f'{delta:+.3f} mm  AABB={aabb}  SAT={result}  expected={expected}')
    assert aabb and result == expected
