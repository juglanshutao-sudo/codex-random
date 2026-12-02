"""Deterministic independent moment check for strictly bounded cases.

Integrate over the two independent voltage errors. The positive reference
resistor and common offset are analytically marginalized.
"""
import numpy as np
from numpy.polynomial.legendre import leggauss

def nodes(width,law,n):
    if not width:
        return np.zeros(1),np.ones(1)
    x,w=leggauss(n)
    if law=="uniform":
        return width*x,w/2
    # Integrate each linear half of the triangular density separately.
    a=(x+1)/2
    return width*np.r_[-a,a],np.tile(w*(1-a)/2,2)

def check(c,n):
    ei,wi=nodes(c.widths[2],c.laws[2],n)
    eo,wo=nodes(c.widths[3],c.laws[3],n)
    weights=wi[:,None]*wo[None,:]
    denominator=c.vin-c.vout+ei[:,None]-eo[None,:]
    output=c.vout+eo
    conditional_mean=c.rref*output/denominator
    mu=np.sum(weights*conditional_mean)
    ref_var=c.widths[0]**2/(3 if c.laws[0]=="uniform" else 6)
    common_var=c.widths[1]**2/(3 if c.laws[1]=="uniform" else 6)
    conditional_var=(ref_var*output**2+(ref_var+c.rref**2)*common_var)/denominator**2
    variance=np.sum(weights*(conditional_var+(conditional_mean-mu)**2))
    return dict(order=n,nodes=weights.size,mean_ohm=mu,sd_ohm=np.sqrt(variance))
