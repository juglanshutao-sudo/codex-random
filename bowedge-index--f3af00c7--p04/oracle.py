"""Separate integration path in incidence angle, exact pixel Gaussian probabilities."""
from math import asin, ceil, degrees, floor, pi, sin
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import ndtr, roots_legendre


def audit_peak(n, sigma, pixel, phase):
    # Uniform illumination implies sin(2i) di in incidence angle i ∈ [0, pi/2].
    # Composite Gauss-Legendre integrates smooth finite pixel probabilities.
    nodes, weights = roots_legendre(24)
    boundaries = np.linspace(0., pi/2, 513)
    halfwidth = (boundaries[1]-boundaries[0])/2
    i = boundaries[:-1, None] + halfwidth * (1 + nodes)
    angles = np.degrees(4 * np.arcsin(np.sin(i)/n) - 2*i)
    w = halfwidth * weights * np.sin(2*i)

    def response(center):
        low = (center - pixel/2 - angles)/sigma
        high = (center + pixel/2 - angles)/sigma
        return np.sum(w * (ndtr(high) - ndtr(low))) / pixel

    def neg_edge(i):
        return -degrees(4*asin(sin(i)/n)-2*i)
    rainbow = -minimize_scalar(neg_edge, bounds=(0, pi/2), method="bounded").fun
    # Locate the continuous near-caustic mode then inspect discrete neighbors.
    cont = minimize_scalar(lambda c: -response(c), bounds=(rainbow-3*sigma-pixel,
                           rainbow+pixel), method="bounded").x
    near = floor(cont/pixel-phase-0.5)
    centers = (np.arange(near-2, near+4) + phase + 0.5) * pixel
    readings = np.array([response(center) for center in centers])
    k = np.argmax(readings)
    a, b, c = readings[k-1:k+2]
    return float(centers[k] + 0.5 * pixel * (a-c)/(a+c-2*b))
