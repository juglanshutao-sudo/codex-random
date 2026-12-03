"""Camera score. Position and velocity are given in display pixels and seconds."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORE = json.loads((ROOT / "inputs/score.json").read_text())
W, H, FPS = (SCORE[key] for key in ("width", "height", "fps"))
SHOTS = SCORE["shots"]
CUTS = [int(s["seconds"][0]*FPS) for s in SHOTS[1:]]


def shot_at(t):
    return next((shot for shot in SHOTS if t < shot["seconds"][1]), SHOTS[-1])


def camera(shot, t):
    """Hermite interpolation keeps both endpoints' specified velocities."""
    keys = shot["keys"]
    for left, right in zip(keys, keys[1:]):
        if t <= right[0]:
            dt = right[0] - left[0]
            u = min(1, max(0, (t-left[0])/dt))
            u2, u3 = u*u, u*u*u
            return tuple((2*u3-3*u2+1)*left[i] + (u3-2*u2+u)*dt*left[i+3]
                         + (-2*u3+3*u2)*right[i] + (u3-u2)*dt*right[i+3]
                         for i in (1, 2, 3))
    return tuple(keys[-1][1:4])


def angle(t):
    return math.radians(-38 + 71*t + 16*math.sin(t*0.61))


def validate():
    assert [s["seconds"][0] for s in SHOTS] == [0] + [s["seconds"][1] for s in SHOTS[:-1]]
    assert SHOTS[-1]["seconds"][1] == SCORE["duration"]
    for shot in SHOTS:
        keys = shot["keys"]
        assert [keys[0][0],keys[-1][0]] == shot["seconds"]
        assert all(len(k)==7 and k[3]>0 for k in keys)
        assert all(a[0]<b[0] for a,b in zip(keys, keys[1:]))
    assert all(a["keys"][-1] == b["keys"][0] for a,b in zip(SHOTS,SHOTS[1:]))
