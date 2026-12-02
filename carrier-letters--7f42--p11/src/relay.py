"""A three-tap knock travels continuously through the wall at chapter boundaries."""
import numpy as np
from scipy import signal
from .sound import RATE, carrier, level


def traveling_knock(spec, seed):
    before = round(RATE * spec['before'])
    after = round(RATE * spec['after'])
    length = before + after
    t = np.arange(length) / RATE
    # A single carrier crosses the edit so its phase and noise texture remain continuous.
    room = carrier(spec['material'], length, seed)
    contour = np.maximum(0, np.sin(np.pi * np.arange(length)/(length-1)))**1.65
    sound = room * contour * .35
    for onset, pitch in zip(spec['beats'],spec['pitches']):
        i = round(onset * before)
        age = t[:length-i]
        band = signal.sosfilt(signal.butter(2, [pitch*.71,pitch*1.38],
                              btype='bandpass',fs=RATE,output='sos'),room[i:])
        strike = level(band,.115) * (1-np.exp(-age*450)) * np.exp(-age*21)
        sound[i:] += strike * contour[i:]
    pan = np.linspace(*spec['travel'],length)
    angle = (pan+1)*np.pi/4
    return np.column_stack((np.cos(angle)*sound,np.sin(angle)*sound)),before


def join_scenes(stages, relays, seed):
    """Overlay only the nonspeaking end/start handles of adjacent scenes."""
    for i,spec in enumerate(relays):
        relay,cut = traveling_knock(spec,seed+8000+i)
        if cut > len(stages[i]) or len(relay)-cut > len(stages[i+1]):
            raise ValueError("relay extends outside its adjacent scenes")
        stages[i][-cut:] += relay[:cut]
        stages[i+1][:len(relay)-cut] += relay[cut:]
