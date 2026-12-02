"""Independent feasibility experiment: normalized-vector midpoint vs degree midpoint."""
import math


def vector(lat, lon):
    a, b = map(math.radians, (lat, lon))
    return math.cos(a)*math.cos(b), math.cos(a)*math.sin(b), math.sin(a)


def angle(a, b):
    # Chord formula independent of the atan2(cross,dot) production path.
    return 2*math.asin(min(1, math.dist(a, b)/2))


for start, end in [((0,179),(0,-179)), ((70,-45),(70,45))]:
    a, b = vector(*start), vector(*end)
    add = tuple(i+j for i,j in zip(a,b))
    middle = tuple(i/math.hypot(*add) for i in add)
    lat, lon = math.degrees(math.asin(middle[2])), math.degrees(math.atan2(middle[1],middle[0]))
    naive = vector(*[(x+y)/2 for x,y in zip(start,end)])
    split_error = abs(angle(a,middle) - angle(middle,b))*6371008.8
    naive_error = angle(naive,middle)*6371008.8
    print(f"{start} → {end}   midpoint=({lat:.7f},{lon:.7f})   split error={split_error:.9f} m   naive error={naive_error:.1f} m")
    assert split_error < 1e-6 and naive_error > 1000
a, b = vector(0,0), vector(0,180)
print("Antipodal midpoint vector norm =", math.hypot(*(x+y for x,y in zip(a,b))))
assert math.hypot(*(x+y for x,y in zip(a,b))) < 1e-14
