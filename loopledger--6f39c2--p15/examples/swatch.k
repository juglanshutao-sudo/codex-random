;!knitout-2
;;Carriers: A B
; Stack A/B and move both onto an occupied opposite bed.
tuck + f3 A
tuck - f3 B
tuck + b1 A
rack 2
xfer f3 b1
knit - b1 A B
rack -1
xfer b1 f0
tuck + f0 B
knit - f0 A
drop f0
