"""Overlap recovery spike: no page labels, known grid, one missing cell."""
from itertools import permutations
from pathlib import Path

import numpy as np
import pymupdf as pdf
from scipy.ndimage import maximum_filter

src=Path(__file__).resolve().parents[1]/"examples"/"missing.pdf"
doc=pdf.open(src)
# Match at 2 px/mm; remove threshold antialias differences with 1px tolerance.
images=[]
for page in doc:
    pix=page.get_pixmap(matrix=pdf.Matrix(2*25.4/72,2*25.4/72),colorspace=pdf.csGRAY)
    images.append(np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)[:594,:420]<220)
scores=np.zeros((2,9,9))
for a,A in enumerate(images,1):
 for b,B in enumerate(images,1):
  for d,(u,v) in enumerate([(A[:,-24:],B[:,:24]),(A[-24:],B[:24])]):
   den=u.sum()+v.sum()
   if den:
    hits=(u&maximum_filter(v,3)).sum()+(v&maximum_filter(u,3)).sum()
    scores[d,a,b]=2*hits/den-1
layouts=np.array(list(permutations(range(9))),dtype=np.uint8)
score=np.zeros(len(layouts))
for i in range(9):
 for d,j in [(0,i+1),(1,i+3)]:
  if (d==0 and i%3==2) or j>=9: continue
  score+=scores[d,layouts[:,i],layouts[:,j]]
for idx in np.argsort(-score)[:3]:
 print(layouts[idx].reshape(3,3).tolist(), round(score[idx],4))
print("expected [[2,5,7],[4,0,1],[8,6,3]]")
