.extern archive consume Full Offline
slot track
open track
outer:
push 17
inner:
call archive track
after_call:
drop
jump finish
retry:
drop
; Full was raised before the call consumed track.
throw Offline
outer_end:
finish:
ret
abandon:
drop
close track
ret
.catch outer outer_end Offline abandon
.catch inner after_call Full retry
