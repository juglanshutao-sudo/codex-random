"""Shared timing for the bird, the flexible canopy, and its synchronized foley."""
import math


WINDOWS = {
    'shelter':(.55,.875),
    'leave':(.35,.95),
    'return':(0,.5625),
}


def window(shot):
    return shot.get('airborne',WINDOWS[shot['id']])


def flight_phase(shot,t):
    a,b=window(shot)
    return min(1,max(0,(t/shot['seconds']-a)/(b-a)))


def impact_frame(shot,fps):
    """Time the sound on the first picture frame with both feet down."""
    end=window(shot)[1]*shot['seconds']
    return math.ceil(end*fps-1e-9)


def roof_dip(shot,t):
    since=t-window(shot)[1]*shot['seconds']
    if since<0: return 0
    return 11*math.sin(24*since)*math.exp(-8*since)
