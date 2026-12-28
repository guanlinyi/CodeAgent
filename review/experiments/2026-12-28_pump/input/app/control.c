#define TASK(name) void name(void)
extern void Pump_Write(int on);
static int level;
void Sample(int input) { level = input; }
TASK(PumpTask) {
    Pump_Write(level > 80);
}
