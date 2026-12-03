; The initial and retry read must both fail to expose the missing cleanup.
.throws IO
slot track
open track
work:
read track
done:
drop
close track
ret
retry:
drop
read track
drop
close track
ret
.catch work done IO retry
