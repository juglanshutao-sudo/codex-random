"""Count distinct visible shapes inside each initially flat story bay."""
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
rows=[]
for stage in range(1,5):
    with Image.open(ROOT/'edition'/'impressions'/f'{stage}.png') as img:
        scale=img.width//960
        observations=[]
        for zone,x in enumerate((22,252,482,712),1):
            bounds=[x+7,368,x+207,545]
            area=img.crop(tuple(v*scale for v in bounds))
            counts=area.getcolors(10)
            different=area.width*area.height-max(n for n,_ in counts)
            assert (different>0) == (stage>=zone)
            observations.append({'bay':zone,'bounds_on_960_grid':bounds,
                                 'distinct_colors':len(counts),
                                 'pixels_outside_dominant_color':different,
                                 'total_pixels':area.width*area.height})
        rows.append({'stage':stage,'bays':observations})
print(json.dumps(rows,indent=2))
