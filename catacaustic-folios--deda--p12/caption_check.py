"""Bounding-box regression derived from external review; use public PNG export."""
import json
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from verify import ROOT, run


def check():
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        src = folder/'long.json'
        spec = json.loads((ROOT/'recipes/01-perihelion.json').read_text())
        spec.update(title='THE WANDERING MIRROR',subtitle='W'*65)
        src.write_text(json.dumps(spec))
        for w in (240,480,960):
            dest = folder/'print.png'
            run(src,dest,'--width',w)
            arr = np.array(Image.open(dest).convert('L'))
            row_ranges = [(975,1065),(1070,1118)]
            bounds = []
            for y0,y1 in row_ranges:
                crop = arr[round(y0*w/1000):round(y1*w/1000)]
                columns = np.where((crop<150).any(axis=0))[0]
                assert len(columns) and columns[0]>=w*.028 and columns[-1] < w*.965
                bounds.append([int(columns[0]),int(columns[-1])])
            results.append(dict(width=w,title_and_subtitle_x=bounds))
    return results


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
