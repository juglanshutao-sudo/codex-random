"""A first-order point-scatterer score in the horizontal plane."""

import math
import numpy as np

SPEED = 343.0
RATE = 48000
EAR_GAP = 0.18


def leg(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def arrivals(source, ear, posts):
    """Direct and single-bounce arrivals, in seconds, and relative pressure."""
    distance = leg(source, ear)
    direct = (distance / SPEED, 0.65 / (1.0 + distance))
    echoes = []
    for post in posts:
        outward, inward = leg(source, post), leg(post, ear)
        weight = 0.65 / math.sqrt((1.0 + outward) * (1.0 + inward))
        echoes.append(((outward + inward) / SPEED, weight))
    return direct, echoes


def deposit(channel, signal, sample, gain):
    """Split each sample linearly between its neighboring sample positions."""
    index = math.floor(sample)
    fraction = sample - index
    end = index + len(signal)
    if index < 0 or end >= len(channel):
        raise ValueError("arrival or instrument release lies outside the movement")
    channel[index:end] += signal * (gain * (1.0 - fraction))
    channel[index + 1:end + 1] += signal * (gain * fraction)
