"""Signed axes, label exchange and the two kinds of degeneracy."""
import math
import json
import numpy as np
from eiglab import acute, metrics, plane_rotation, coupling

a = np.diag([1.,1.05,2.])
zero = metrics(a,a)
assert zero["axis1_deg"] == zero["plane_deg"] == 0
e = np.eye(3)
assert acute(e[:,1],-e[:,1])==0
rows = {"zero_plane":zero["plane_deg"],"sign_flip_axis":acute(e[:,1],-e[:,1])}
for plane,degree in (("12",45),("23",30)):
    r=plane_rotation(plane,degree)
    m=metrics(a,r@a@r.T)
    expected = 0 if plane=="12" else degree
    assert abs(m["plane_deg"]-expected)<2e-7
    assert abs(m["axis2_deg"]-degree)<2e-7
    rows["rotation_"+plane]=m
swapped=metrics(a,np.diag([1.05,1.,2.]))
assert swapped["axis1_deg"]==90 and swapped["matched_max_deg"]==0 and swapped["plane_deg"]==0
rows["permutation"]=swapped
for tag,x in (("inner_repeat",[1,1,2]),("outer_repeat",[1,2,2]),("below_resolution",[1,np.nextafter(1.,2.),2])):
    m=metrics(np.diag(x),np.diag(x))
    assert m["axis1_deg"] == (0.0 if tag=="outer_repeat" else None)
    assert m["axis2_deg"] is None and m["matched_max_deg"] is None
    assert (m["plane_deg"] is None)==(tag=="outer_repeat")
    rows[tag]=m
a=np.diag([1.,1.00000001,1.00050001])
m=metrics(a,a+coupling(.001,0))
assert abs(m["plane_deg"]-90)<2e-7 and not m["weyl_isolated"]
rows["boundary_crossing"]=m
for g in (1.,.01,.0005):
    a=np.diag([1.,1.00000001,1.00000001+g])
    m=metrics(a,a+coupling(.001,90))
    predicted=math.degrees(.5*math.atan2(.002,g))
    assert abs(m["plane_deg"]-predicted)<2e-7
    rows["analytic_"+str(g)]={"expected":predicted,"measured":m["plane_deg"]}
print(json.dumps(rows,indent=2,allow_nan=False))
