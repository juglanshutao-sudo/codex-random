scope mix
slot track
open track
guard:
read track
unguarded:
drop
close track
end mix
ret
cleanup:
drop
ret
.catch guard unguarded IO cleanup
