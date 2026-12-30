/* Renode STM32F4 only. CAN1 mailbox zero -> virtual hub -> CAN2 FIFO zero. */
#include <stdint.h>
#include <string.h>

#define REG(base, off) (*(volatile uint32_t *)((base) + (off)))
#define TX(off) REG(0x40006400u, off)
#define RX(off) REG(0x40006800u, off)

static void init_bus(void) {
    TX(0) = 1;
    RX(0) = 1;
    TX(0x200) = (14u << 8) | 1;
    TX(0x20c) = 1u << 14;
    TX(0x2b0) = TX(0x2b4) = 0;
    TX(0x21c) = 1u << 14;
    TX(0x200) = 14u << 8;
    TX(0) = 0;
    RX(0) = 0;
}

static int exchange(uint32_t id, unsigned size, const uint8_t *data, uint8_t *received) {
    uint32_t words[2];
    memcpy(words, data, 8);
    TX(0x184) = size;
    TX(0x188) = words[0];
    TX(0x18c) = words[1];
    TX(0x180) = id | 1;
    unsigned timeout = 200000;
    while (!(RX(0x0c) & 3)) {
        if (!--timeout) return 5;
    }
    if (RX(0x1b0) != id || (RX(0x1b4) & 15) != size) return 6;
    words[0] = RX(0x1b8);
    words[1] = RX(0x1bc);
    memcpy(received, words, 8);
    RX(0x0c) = 32;
    TX(8) = 1;
    return 0;
}

extern int run_cases(void);
__attribute__((noinline,noreturn)) void verdict(int result) {
    for (;;) __asm volatile("wfi" :: "r"(result));
}
void reset(void) {
    init_bus();
    verdict(run_cases());
}
__attribute__((section(".vectors"),used))
const unsigned vectors[] = { 0x20040000, (unsigned)reset };
