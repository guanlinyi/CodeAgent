ENTRY(reset)
MEMORY {
 FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 2M
 RAM (rw) : ORIGIN = 0x20000000, LENGTH = 240K
}
SECTIONS {
 .text : { KEEP(*(.vectors)) *(.text*) *(.rodata*) } > FLASH
 .data : { *(.data*) } > RAM
 .bss : { *(.bss*) *(COMMON) } > RAM
}
