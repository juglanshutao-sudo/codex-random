ENTRY(_start)
PHDRS {
    first PT_LOAD FLAGS(5);
    readonly PT_LOAD FLAGS(4);
    second PT_LOAD FLAGS(5);
}
SECTIONS {
    . = 0x4000;
    .first : { *(.first) } :first
    .constant : { *(.constant) } :readonly
    .second : { *(.second) } :second
    .tail (NOLOAD) : { *(.tail) } :second
    .debug_line 0 : { *(.debug_line) } :NONE
}
