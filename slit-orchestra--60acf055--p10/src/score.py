"""The authored score. A mark controls the width of a transparent ribbon."""
import numpy as np

RATE, WIDTH, SECONDS = 8000, 96, 12
TITLES = ("Ticket wheel", "The night corridor", "Last departure")
NAMES = ("01-ticket-wheel", "02-night-corridor", "03-last-departure")
# A single three-note call recurs on the ticket punch, in the corridor, at the exit.
CALL = (293.665, 349.228, 440.0)
# Periodic pen profiles: (fraction of a cycle, signed displacement of an edge).
PENS = {
    'tooth': ([0,.06,.16,.47,.53,.85,1], [-.7,.75,1,.82,-.82,-.92,-.7]),
    'bell': ([0,.13,.23,.38,.51,.66,.79,.90,1], [0,.75,1,.64,0,-.70,-1,-.58,0]),
    'notch': ([0,.37,.45,.53,.62,.91,1], [-.64,.95,.82,-.25,.21,-.87,-.64]),
}

def mark(ribbons, lane, start, duration, pitch, amplitude, pen, *, attack=.015,
         release=.06, decay=0., bend=0., tremolo=0.):
    """Lay a scaled pen outline along one voice's section of the clear film."""
    begin = round(start * RATE)
    stop = min(len(ribbons), round((start + duration) * RATE))
    if stop <= begin:
        return
    t = np.arange(stop - begin) / RATE
    edge = np.minimum(1, t / attack) * np.clip((duration - t) / release, 0, 1)
    edge = np.sin(edge * np.pi / 2)**2 * np.exp(-decay * t)
    phase = pitch * t + .5 * bend / duration * t**2
    phase += tremolo * np.sin(2*np.pi*4.2*t)
    ribbons[begin:stop, lane] += amplitude * edge * np.interp(phase % 1, *PENS[pen])

def draw_act(act):
    voices = np.zeros((RATE * SECONDS, 3))
    def draw(*args, **kwargs):
        mark(voices, *args, **kwargs)
    if act == 0:
        # Twelve half-bars; a second punch enters across the first wheel.
        for i, pitches in enumerate(((0,1,2), (0,1), (2,1,0), (2,2,1),
                                     (0,1,2), (1,), (0,2,1), (0,1),
                                     (2,1,0), (2,2,1), (0,1,2), (0,))):
            for j, note in enumerate(pitches):
                draw(0,i+.09+j*.235,.19,CALL[note]*(.5 if i in (3,9) else 1),
                     .94,'tooth',decay=6.2,release=.04,bend=-12)
            draw(1,i+.035,.43,73.416 if i<8 else 87.307,.91,'bell',decay=5,bend=-12)
            if i in (1,3,4,6,7,9,10):
                draw(2,i+.63,.24,711+(i%3)*126,.85,'notch',decay=9,bend=-190)
    elif act == 1:
        for t, length, pitch in ((.10,3.85,146.83),(3.60,3.22,174.61),
                                 (6.68,3.21,220),(9.66,2.1,146.83)):
            draw(0,t,length,pitch,.80,'bell',attack=.63,release=.75,bend=-2,tremolo=.16)
        for t,pitch in ((1.,220),(3.8,261.63),(6.93,329.63),(9.7,220)):
            draw(1,t,1.96,pitch,.82,'bell',attack=.47,release=.55,bend=4)
        for t,note in ((.65,0),(2.46,1),(4.65,2),(7.55,1),(10.2,0)):
            draw(2,t,.67,CALL[note]*2,.93,'notch',attack=.04,decay=3.4,release=.19)
            draw(2,t+.73,.46,CALL[note]*2,.32,'notch',attack=.04,decay=4.8)
    else:
        for t, pitch, length in ((.1,220,1.1),(1.35,293.665,.68),(2.12,349.228,.50),
                                 (2.83,440,.93),(4.03,349.228,1.48),(6.02,293.665,1.65),
                                 (8.10,220,1.22),(10.06,146.83,1.67)):
            draw(0,t,length,pitch,.87,'notch',attack=.08,release=length*.54,bend=-pitch*.19)
        for i,t in enumerate((.18,.63,1.05,1.51,1.89,2.31,2.72,3.12,3.55,4.02,
                              4.54,5.13,5.81,6.59,7.49,8.65,10.12)):
            draw(1,t,.32,110-i*2,.87*(1-i/24),'tooth',decay=6.5,bend=-30)
        for j,note in enumerate((0,1,2,2,1,0)):
            draw(2,.45+j*.407,.32,CALL[note]*2,.85,'bell',decay=3.5)
        for j,note in enumerate((2,1,0)):
            draw(2,7.3+j*1.28,.68,CALL[note],.70-j*.11,'bell',decay=2.8)
    # Three independent cut edges. Fractional edge coverage provides grayscale AA.
    columns = []
    for lane, room in enumerate((42,32,22)):
        extent = (0.50 + .475*np.clip(voices[:,lane],-1,1))*room
        # Each edge grows inward from alternating sides of the nib.
        pixels = np.clip(extent[:,None] - np.arange(room),0,1)
        columns.append(pixels if lane != 1 else pixels[:,::-1])
    strip = np.rint(np.column_stack(columns)*255).astype('uint8')
    return np.concatenate(np.split(strip,SECONDS),axis=1)
