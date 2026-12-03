slot track
open track
again:
read track
after_read:
drop
jump decide
recovered:
drop
decide:
coin
branch again
close track
ret
.catch again after_read IO recovered
