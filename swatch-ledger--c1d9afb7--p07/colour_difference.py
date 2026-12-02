"""CIEDE2000 for two CIELAB triples under unit parametric factors."""
from fractions import Fraction
from math import atan2, cos, degrees, exp, hypot, radians, sin, sqrt


def chroma_weight(chroma):
    """sqrt(C^7 / (C^7 + 25^7)), avoiding large powers of chroma."""
    if chroma < 25:
        ratio = (chroma / 25) ** 7
        return sqrt(ratio / (1 + ratio))
    return 1 / sqrt(1 + (25 / chroma) ** 7)


def delta_e_00(reference, measured):
    l1, a1, b1 = reference
    l2, a2, b2 = measured
    mean_chroma = (hypot(a1, b1) + hypot(a2, b2)) / 2
    gain = 1 + (1 - chroma_weight(mean_chroma)) / 2
    a1p, a2p = gain * a1, gain * a2
    c1, c2 = hypot(a1p, b1), hypot(a2p, b2)
    h1 = degrees(atan2(b1, a1p)) % 360 if c1 else 0
    h2 = degrees(atan2(b2, a2p)) % 360 if c2 else 0

    hue_delta = h2 - h1
    hue_mean = (h1 + h2) / 2
    if c1 == 0 or c2 == 0:
        hue_delta, hue_mean = 0, h1 + h2
    elif (b1 < 0) != (b2 < 0):
        # Only opposite half-planes can have a raw angle gap above 180.
        # The adjusted determinant has the same sign as the unadjusted
        # determinant because the common factor multiplying a* is positive.
        # Its exact sign distinguishes both sides of an antipodal pair even
        # when both atan2 differences round to precisely 180 degrees.
        x1y2 = Fraction(a1) * Fraction(b2)
        y1x2 = Fraction(b1) * Fraction(a2)
        cross = x1y2 - y1x2
        wraps = cross > 0 if b1 < 0 else cross < 0
        if wraps:
            hue_delta += 360 if b1 < 0 else -360
            # On this branch the angle sum lies between 180 and 540.
            # The sign of its sine places the mean on the proper side of zero.
            hue_mean += 180 if x1y2 + y1x2 < 0 else -180

    chroma_mean = (c1 + c2) / 2
    light_offset = (l1 + l2) / 2 - 50
    light_scale = 1 + 0.015 * light_offset**2 / sqrt(20 + light_offset**2)
    chroma_scale = 1 + 0.045 * chroma_mean
    hue_shape = (1 - 0.17 * cos(radians(hue_mean - 30))
                 + 0.24 * cos(radians(2 * hue_mean))
                 + 0.32 * cos(radians(3 * hue_mean + 6))
                 - 0.20 * cos(radians(4 * hue_mean - 63)))
    hue_scale = 1 + 0.015 * chroma_mean * hue_shape
    blue_rotation = 30 * exp(-((hue_mean - 275) / 25) ** 2)
    rotation = -2 * chroma_weight(chroma_mean) * sin(radians(2 * blue_rotation))

    light = (l2 - l1) / light_scale
    chroma = (c2 - c1) / chroma_scale
    hue = 2 * sqrt(c1) * sqrt(c2) * sin(radians(hue_delta / 2)) / hue_scale
    return sqrt(light**2 + chroma**2 + hue**2 + rotation * chroma * hue)
