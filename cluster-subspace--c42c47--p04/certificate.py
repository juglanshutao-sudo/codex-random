"""Exact-rational residual certificate for the sine between two eigenplanes.

Matrices and candidate normals are interpreted as the exact values of their
binary64 entries. Only the final upper estimates are rounded, towards +inf.
"""
import math
from fractions import Fraction


def upper_float(x):
    value = float(x)
    return math.nextafter(value, math.inf) if Fraction(value) < x else value


def upper_sqrt(q):
    if q == 0:
        return 0.
    # Rescale before conversion so a positive tiny squared norm cannot
    # underflow to zero prior to taking its square root.
    power = (q.numerator.bit_length() - q.denominator.bit_length()) // 2
    factor = Fraction(2) ** power
    guess = math.ldexp(math.sqrt(float(q / (factor*factor))), power)
    while Fraction(guess)**2 < q:
        guess = math.nextafter(guess, math.inf)
    return guess


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def normal_error(matrix, w, gap):
    """Bound sine to the true top normal with an exact inertia check."""
    if gap <= 0:
        return None
    # A sorted diagonal matrix has an exactly known top eigendirection.
    if (w[0] == w[1] == 0 and w[2] != 0 and
            matrix[0,1] == matrix[0,2] == matrix[1,2] == 0 and
            max(matrix[0,0],matrix[1,1]) < matrix[2,2]):
        return 0.
    rows = [[Fraction(x) for x in row] for row in matrix]
    h = dot(w,w)
    bw = [dot(row,w) for row in rows]
    rho = dot(bw,w) / h
    beta = rho - Fraction(gap)/2
    d,e,f = [beta-rows[i][i] for i in range(3)]
    x,y,z = [-rows[0][1], -rows[0][2], -rows[1][2]]
    det = d*e*f + 2*x*y*z - d*z*z - e*y*y - f*x*x
    # det<0 implies one or three eigenvalues lie above beta; its position
    # at or above the mean rules out three, hence lambda_2 < beta < lambda_3.
    if det >= 0 or 3*beta < sum(rows[i][i] for i in range(3)):
        return None
    residual = [v - rho*t for v,t in zip(bw,w)]
    error_sq = dot(residual,residual) / (h * (rho-beta)**2)
    return upper_sqrt(min(Fraction(1),error_sq))


def plane_certificate(a, b, u, v, gap_a, gap_b):
    u,v = [list(map(Fraction,axis)) for axis in (u,v)]
    err_a = normal_error(a,u,gap_a)
    err_b = normal_error(b,v,gap_b)
    if err_a is None or err_b is None:
        return None
    # An exact squared angle between the two represented trial normals.
    sin_sq = 1 - dot(u,v)**2 / (dot(u,u)*dot(v,v))
    return min(1.,upper_float(sum(map(Fraction,(upper_sqrt(sin_sq),err_a,err_b)))))


def verified_ratio(estimate, certificate):
    if estimate is None or certificate is None:
        return None
    # If an independently certified cap is only a few ulps above the
    # textbook quotient, round outwards to it. Larger discrepancies abstain.
    if estimate + 64*math.ulp(1.) < certificate:
        return None
    return max(estimate, certificate)
