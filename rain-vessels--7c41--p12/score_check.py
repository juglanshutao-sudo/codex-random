"""Capture the plotted fill path and test the gap reproduced by independent review."""
import copy
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from matplotlib.axes import Axes

from draw_score import draw
from render import BASE, FIELDS, table


def inspect():
    probe = copy.deepcopy(json.loads((BASE/"scene.json").read_text()))
    vessel = probe["vessels"][0]
    vessel.update(initial=1.0,leak_per_s=1.0)
    probe.update(duration_s=10,vessels=[vessel],sections=[{"end":10}],eave_drops=[])
    tested = []
    for time in (None,4.0):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            rows = []
            if time is not None:
                rows.append(dict(vessel=vessel["id"],time_s=time,fill_before=np.exp(-time),
                                 fill_after=0.8,contact="wall"))
            table(path/"events.csv",FIELDS,rows)
            table(path/"weather.csv",["start","end","state","arrivals_per_s"],
                  [dict(start=0,end=10,state="mist",arrivals_per_s=0)])
            (path/"performance.json").write_text(json.dumps(probe))
            captured = []
            original = Axes.plot
            def take(ax,x,y,*args,**kwargs):
                captured.append((np.array(x),np.array(y)/100))
                return original(ax,x,y,*args,**kwargs)
            with patch.object(Axes,"plot",take):
                draw(path)
            x,y = captured[0]
            t = np.linspace(0,10,2001)
            expected = np.exp(-t)
            if time is not None:
                expected[t>=time] = 0.8*np.exp(-(t[t>=time]-time))
                values = y[x==time]
                assert np.allclose(values,[np.exp(-time),0.8])
            error = float(max(abs(np.interp(t,x,y)-expected)))
            print(f"drop={time}, max fill error {error:.8f}, t=5 plotted={np.interp(5,x,y):.8f}")
            assert error <= 0.0002
            tested.append(error)
    return tested


if __name__ == "__main__":
    inspect()
