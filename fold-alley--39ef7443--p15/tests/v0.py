from math import cos, sin, radians, dist

h, d = 42, 19
maximum = 0
for theta in range(181):
    a = radians(theta)
    back = (h*cos(a), h*sin(a))
    front = (d, 0)
    ridge = (back[0]+d, back[1])
    expected = ((back, ridge, d), (ridge, front, h))
    maximum = max(maximum, *(abs(dist(i,j)-length) for i,j,length in expected))
    if theta in (0, 45, 90, 180):
        print(theta, 'back/ridge/front', [[round(v,6) for v in p] for p in (back,ridge,front)])
    if theta == 90: assert dist(ridge,(d,h)) < 1e-9
    if theta == 180: assert all(abs(p[0]-v)<1e-9 for p,v in zip((back,ridge,front),(-42,-23,19)))
assert maximum < 1e-9
print('maximum panel-length residual mm', maximum)
