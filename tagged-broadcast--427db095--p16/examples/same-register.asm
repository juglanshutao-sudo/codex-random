# Slow older result, younger write, and a reader of each.
.init R2 2
.init R3 3
.init R4 4
.init R5 5
MUL R1, R2, R3
ADD R6, R1, R4
ADD R1, R4, R5
SUB R7, R1, R2
