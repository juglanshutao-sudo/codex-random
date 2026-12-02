"""Three exact unit squares for the stage-zero falsification check."""
from fractions import Fraction

def double_area(ring):
    result = 0
    for (x, y), (u, v) in zip(ring, ring[1:] + ring[:1]):
        result += x * v - y * u
    return result

print("offset,original_area,stored_area,raw_area,translated_area")
for shift in (0, 2**30, 2**54):
    ring = [(shift+x, shift+y) for x,y in [(0,0), (1,0), (1,1), (0,1)]]
    stored = [(float(x),float(y)) for x,y in ring]
    stored_exact = [(Fraction(x),Fraction(y)) for x,y in stored]
    centered = [(x-stored[0][0],y-stored[0][1]) for x,y in stored]
    print(shift, Fraction(double_area(ring),2), Fraction(double_area(stored_exact),2),
          double_area(stored)/2, double_area(centered)/2, sep=",")
