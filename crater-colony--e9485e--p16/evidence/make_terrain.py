"""Render an original lunar survey engraving. Optional Pillow and NumPy."""
from pathlib import Path
import numpy as np
from PIL import Image
w,h=1000,800
y,x=np.mgrid[0:h,0:w]
z=6*np.sin(x/113+y/209)+4*np.cos(x/72-y/89)+1.4*np.sin(x/31+y/37)
for cx,cy,r,d in [(804,130,158,44),(601,385,131,27),(118,515,131,32),(602,60,41,12),(307,174,40,17),(953,673,150,33),(385,610,58,18)]:
    u=np.hypot((x-cx)*1.08,(y-cy)*.94)/r
    z+=d*(np.exp(-((u-1)/.18)**2)-1.15*np.exp(-(u/.78)**2))
line=np.exp(-(np.abs((z+1.2)%2.4-1.2)/.19)**2)
light=np.clip((np.gradient(z,axis=1)-np.gradient(z,axis=0))*26,-12,12)+24*line
grain=np.random.default_rng(1603).normal(0,1.9,(h,w))
rgb=np.stack([19+light*.62+grain,34+light*.92+grain,37+light*.91+grain],axis=2)
Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(Path(__file__).resolve().parents[1]/'terrain.jpg',quality=86)
