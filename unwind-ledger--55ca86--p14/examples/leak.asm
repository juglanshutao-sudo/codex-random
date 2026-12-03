.throws IO
slot track
open track
first:
read track
drop
second:
read track
drop
close track
ret
cleanup:
drop
close track
ret
; Off-by-one interval protects only the first read.
.catch first second IO cleanup
