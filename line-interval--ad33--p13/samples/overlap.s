# Two real executable islands with a read-only gap and a zero-fill tail.
.section .first,"ax",@progbits
.globl _start
_start:
.byte 0x90,0x90,0x90,0x90
.section .constant,"a",@progbits
.long 0
.section .second,"ax",@progbits
.byte 0x90,0x90,0x90,0xc3
.section .tail,"aw",@nobits
.skip 4
.section .debug_line,"",@progbits
.long end_unit - unit
unit:
.short 5
.byte 8,0
.long program - header
header:
.byte 1,1,1,-5,14,13
.byte 0,1,1,1,1,0,0,0,1,0,0,1
.byte 1,1,8,1
.asciz "."
.byte 2,1,8,2,15,1
.asciz "overlap.c"
.byte 0
program:
# Raw A: [_start-2, _start+14), line 31.
.byte 0,9,2
.quad _start-2
.byte 4,0,3,30,1,2,16,0,1,1
# Raw B: [_start+2, _start+10), line 42.
.byte 0,9,2
.quad _start+2
.byte 4,0,3,41,1,2,8,0,1,1
end_unit:
.section .note.GNU-stack,"",@progbits
