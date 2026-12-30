ENTRY(reset)
SECTIONS {
 .text 0x08000000 : { KEEP(*(.vectors)) *(.text*) *(.rodata*) }
 .data 0x20000000 : { *(.data*) }
 .bss : { *(.bss*) }
}
