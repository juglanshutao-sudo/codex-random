import time
from necklace import MultisetIndex
for n in [128,512,1024]:
 ix=MultisetIndex(f"{i:04}" for i in range(n))
 t=time.perf_counter()
 for r in range(ix.total-20,ix.total):assert ix.rank(ix.unrank(r))==r
 print(n, round(time.perf_counter()-t,6))
