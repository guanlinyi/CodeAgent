ENTRY(reset)
SECTIONS {
  .text 0x08000000 : { *(.vectors) *(.text*) }
  .bss 0x20000000 : { *(.bss*) }
}
