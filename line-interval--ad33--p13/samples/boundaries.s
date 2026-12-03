# Two disjoint line sequences. Row addresses are relative to _start.
.text
.globl _start
_start:
.rept 32
 nop
.endr
.section .debug_line,"",@progbits
.long unit_end - unit_body
unit_body:
.short 5
.byte 8,0
.long header_end - header_body
header_body:
.byte 1,1,1,-5,14,13
.byte 0,1,1,1,1,0,0,0,1,0,0,1
# Directory 0 = "."; file 0 = "edges.c", directory index 0.
.byte 1,1,8,1
.asciz "."
.byte 2,1,8,2,15,1
.asciz "edges.c"
.byte 0
header_end:
.byte 0,9,2
.quad _start
.byte 4,0,3,9,5,2,1            # row +0 line 10 col 2
.byte 3,1,5,4,1                # row +0 line 11 col 4
.byte 49                       # special: +2 bytes, +3 lines -> 14
.byte 2,2,0,1,1                # end sequence +4
.byte 0,9,2
.quad _start+8
.byte 4,0,3,19,1               # row +8 line 20
.byte 2,3,0,1,1                # end sequence +11
unit_end:
.section .note.GNU-stack,"",@progbits
