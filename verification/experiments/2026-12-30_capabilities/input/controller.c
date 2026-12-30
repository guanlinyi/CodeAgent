/* Independent Cortex-M4 fixture. One actuator is shared by two callers. */
volatile unsigned duty;
void apply(unsigned x) { duty = x; }
void sample(void) { apply(12); }
void fallback(void) { apply(0); }
void reset(void) {
    sample();
    sample();
    if (duty == 0) fallback();
    for (;;) __asm volatile("wfi");
}
__attribute__((section(".vectors"))) const unsigned vectors[] = {
    0x20010000, (unsigned)reset
};
