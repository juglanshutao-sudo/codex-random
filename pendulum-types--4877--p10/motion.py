"""Damped normal coordinates and oriented passages through the paper's x=0 gate."""
import math
import sys


class Motion:
    def __init__(self, score, offset=0):
        self.decay = score["decay_per_s"]
        self.amplitude = sum(score["amplitude"])
        self.omega = [math.tau*f for f in score["frequency_hz"]]
        self.coeffs = []
        theta = math.radians(score["mode_angle_deg"])
        self.cos_t, self.sin_t = math.cos(theta), math.sin(theta)
        for amp, phase, shift in zip(score["amplitude"], score["phase_deg"], (0, offset)):
            phi = math.radians(math.remainder(phase+shift, 360))
            self.coeffs.append((amp*math.cos(phi), -amp*math.sin(phi)))

    def point(self, t):
        # Separate phase and time to avoid subtracting nearly equivalent large angles.
        a, b = (c*math.cos(w*t) + s*math.sin(w*t)
                for w, (c,s) in zip(self.omega, self.coeffs))
        envelope = math.exp(-self.decay*t)
        return (envelope*(a*self.cos_t-b*self.sin_t), envelope*(a*self.sin_t+b*self.cos_t))

    def x_velocity(self, t):
        da, db = (w*(-c*math.sin(w*t) + s*math.cos(w*t))
                  for w,(c,s) in zip(self.omega, self.coeffs))
        return math.exp(-self.decay*t)*(da*self.cos_t-db*self.sin_t)-self.decay*self.point(t)[0]

    def sample(self, duration, hz):
        return [self.point(i/hz) for i in range(duration*hz+1)]

    def passages(self, points, hz):
        # Relative tolerance follows the mathematical envelope as it decays.
        end = (len(points)-1)/hz
        tol0 = 32*sys.float_info.epsilon*self.amplitude
        final_tol = tol0*math.exp(-self.decay*end)*(max(self.omega)+self.decay)
        return rightward(points, hz, tol0, self.decay, self.x_velocity(end)>final_tol)


def rightward(points, hz, tol0, decay, final_rising=False):
    """Count negative-to-positive transits on (0,T]. Ignore touches and unresolved sides."""
    events = []
    previous_side = 0
    previous_index = -1
    for index, (x,y) in enumerate(points):
        tolerance = tol0*math.exp(-decay*index/hz)
        if abs(x) <= tolerance:
            continue
        side = 1 if x > 0 else -1
        if previous_side == -1 and side == 1:
            old_x, old_y = points[previous_index]
            if index == previous_index+1:
                q = -old_x/(x-old_x)
                events.append(((previous_index+q)/hz,old_y+q*(y-old_y)))
            else:
                # One timestamp per on-axis run. Its midpoint is independent of
                # incidental sub-tolerance signs; y follows the sampled polyline.
                middle = (previous_index+index)/2
                lower = int(middle)
                weight = middle-lower
                y0 = points[lower][1]
                events.append((middle/hz,y0+weight*(points[lower+1][1]-y0)))
        previous_side, previous_index = side, index
    # A root exactly at T belongs to this window if approached from the left,
    # isolated in the samples, and the analytic velocity leaves to the right.
    if previous_side == -1 and previous_index == len(points)-2 and final_rising:
        events.append(((len(points)-1)/hz,points[-1][1]))
    return events
