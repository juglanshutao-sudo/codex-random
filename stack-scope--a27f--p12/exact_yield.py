"""Exact convolution of independent uniform and triangular dimensions.

A term (t, d, a) in the density transform represents a*exp(-t*s)/s**d.
Convolution adds knots and orders, and multiplies coefficients. Integrating
the resulting density gives a*(x-t)_+**d/d! at each acceptance limit.
"""
from collections import defaultdict
from fractions import Fraction as F
from math import factorial


def kernel(part):
    width = abs(part.c)*(part.hi-part.lo)
    if part.law == 'uniform':
        return [(0,1,1/width), (width,1,-1/width)]
    mode = abs(part.c)*((part.mode-part.lo) if part.c>0 else (part.hi-part.mode))
    if mode == 0:
        # The descending density has a jump at 0 plus two slope changes.
        return [(0,1,2/width), (0,2,-2/width**2), (width,2,2/width**2)]
    if mode == width:
        return [(0,2,2/width**2), (width,2,-2/width**2), (width,1,-2/width)]
    return [(0,2,2/(width*mode)), (mode,2,-2/(mode*(width-mode))),
            (width,2,2/(width*(width-mode)))]


def exact_probability(model, baseline, span, *, max_products=50000, max_variable_parts=18):
    low,high = [x-baseline for x in model.acceptance]
    if not span:
        return {'method':'point mass','fraction':str(int(low <= 0 <= high))}
    if low <= 0 and high >= span:
        return {'method':'support covers acceptance test','fraction':'1'}
    if high <= 0 or low >= span or high == low:
        return {'method':'zero continuous mass in window','fraction':'0'}
    active = [p for p in model.parts if p.c and p.hi>p.lo]
    if len(active)>max_variable_parts:
        return {'method':'unavailable','reason':f'more than {max_variable_parts} variable components'}
    terms = {(F(0),0):F(1)}
    products = 0
    for part in active:
        local = kernel(part)
        required = len(terms)*len(local)
        if products+required > max_products:
            return {'method':'unavailable','reason':f'convolution exceeds {max_products} products'}
        products += required
        following = defaultdict(F)
        for (t,degree),weight in terms.items():
            for shift,order,factor in local:
                following[t+shift,degree+order] += weight*factor
        terms = {key:value for key,value in following.items() if value}

    def cdf(x):
        if x <= 0:
            return F(0)
        if x >= span:
            return F(1)
        return sum(weight*(x-t)**degree/factorial(degree)
                   for (t,degree),weight in terms.items() if t<x)

    probability = cdf(high)-cdf(low)
    return {'method':'rational piecewise-polynomial convolution','fraction':str(probability),
            'probability':float(probability),'products':products,'terms':len(terms)}
