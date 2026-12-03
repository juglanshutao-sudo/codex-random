from fractions import Fraction as F
# One notated quarter of rest on either side of the barline. At q=4 BPM doubles.
cut=4
segments=[(3,4,60),(4,5,120)]
window=sum(F(60*(b-a),bpm) for a,b,bpm in segments)
# A tied bass C spans the same barline even though the treble staff rests.
bass=[(0,4),(4,6)]
assert window==F(3,2)
assert any(a<cut<=b for a,b in bass) and any(a<=cut<b for a,b in bass)
print('upper-staff apparent rest:',window,'s; with tied bass: 0 s')
