from fractions import Fraction as F
centres = [20+i*F(170,4) for i in range(5)]
band = [70+s*(F(12,2)+1) for s in (-1,1)]
assert centres == [20,F(125,2),105,F(295,2),190]
assert band == [63,77]
assert [210-(210-p) for p in band] == band
print('UAL:',list(map(float,centres)),'band:',list(map(float,band)),'double flip OK')
