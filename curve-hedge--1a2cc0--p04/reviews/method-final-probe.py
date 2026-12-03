from itertools import product
import numpy as np
from envelope import interval_certificate
for coeff in ([0,3,-2,3,0],[0,1,0,-1,0],[0,0,0,0,0]):
    years=np.array([1,2,3,5,7])
    scores=[]
    for a,b,c in product(range(-1,2),range(-2,3),range(-2,3)):
        g=np.array([0,a,b,c,0])
        if np.all(abs(np.diff(g))<=np.diff(years)):scores.append(np.dot(g,coeff))
    cert=interval_certificate(years,np.array(coeff),1)
    print('coeff',coeff,'number_feasible_integer_curves',len(scores),'enumerated_minmax',min(scores),max(scores),'certificate',cert['linear_upper_pvbp'],'witness',cert['shift_bp'])
