"""Run from P04 root. Solve both stream temperatures with inlet boundary conditions."""
import csv
import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

errors=[]
for row in csv.DictReader(open('evidence/mesh.csv')):
    n=int(row['cells']); ntu=float(row['ntu']); c=float.fromhex(row['cr_hex']); h=ntu/n
    # Unknowns: T_hot[0:n+1], then T_cold[0:n+1]. Hot and cold inlets oppose.
    mat=lil_matrix((2*n+2,2*n+2))
    b=np.zeros(2*n+2)
    mat[0,0]=1; b[0]=1; mat[1,-1]=1
    for j in range(n):
        hot, cold = j, n+1+j
        # Hot temperature loss balances h times the mean of the two endpoint gaps.
        mat[2+2*j,[hot,hot+1,cold,cold+1]]=[1-h/2,-1-h/2,h/2,h/2]
        # Cold-side terminal difference equals c times the hot-side difference.
        mat[3+2*j,[hot,hot+1,cold,cold+1]]=[-c,c,1,-1]
    temp=spsolve(mat.tocsr(), b)
    errors.append(abs((1-temp[n])-float(row['mesh_epsilon'])))
    if row['case']=='unequal_capacities':
        print(n,'effectiveness',1-temp[n], 'abs error to reference',row['abs_error'])
print('count',len(errors),'max temperature-system discrepancy',max(errors))
