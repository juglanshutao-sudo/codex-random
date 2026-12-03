; Two reads inside a scope. The catch clears the scalar stack.
slot archive
scope mix
slot track
open track
first:
read track
drop
read track
drop
done:
move track archive
jump exit_mix
cleanup:
drop
close track
jump recovered
exit_mix:
end mix
close archive
ret
recovered:
ret
.catch first done IO cleanup
