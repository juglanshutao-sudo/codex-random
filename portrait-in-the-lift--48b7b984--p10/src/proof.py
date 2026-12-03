"""Probe the original exposure before building the edit."""
from pathlib import Path
from hashlib import sha256
import json
from artwork import portrait
from raster import frame

out=Path(__file__).resolve().parents[1]/'evidence/v0'
rows=[]
for take in range(3):
    rows.append([sha256(frame(portrait(i/31)).tobytes()).hexdigest() for i in range(32)])
assert rows[0]==rows[1]==rows[2] and len(set(rows[0]))>=8
print(json.dumps({'dimensions':[800,450],'fps':16,'instances':3,'distinct_poses':len(set(rows[0])),'frames_per_instance':32,'rgb_sha256':rows},indent=2))
