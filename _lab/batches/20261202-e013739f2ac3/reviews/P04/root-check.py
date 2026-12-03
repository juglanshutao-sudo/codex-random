"""Independent exact moments via complete enumeration of four-step random choices."""
from collections import Counter
from fractions import Fraction
from itertools import product
d=[(1,0),(0,1),(-1,0),(0,-1)]
for n in [3,4,5]:
 blind=Counter();growth=Counter();count=0
 max_weight=4*3**(n-1)
 for choices in product(range(4),repeat=n):
  if any((i-j)%4==2 for i,j in zip(choices,choices[1:])):continue
  seen={(0,0)};x=y=0;w=1
  for step in choices:
   w*=sum((x+dx,y+dy) not in seen for dx,dy in d)
   dx,dy=d[step];x+=dx;y+=dy
   if (x,y) in seen:break
   seen.add((x,y))
  else:
   count+=1;blind[max_weight]+=Fraction(1,max_weight);growth[w]+=Fraction(1,w)
 for label,distribution in [('blind',blind),('growth',growth)]:
  variance=sum(w*w*p for w,p in distribution.items())-count**2
  print(n,count,label,'variance',variance)
