#include <stdio.h>
void Sample(int);
void PumpTask(void);
static int actual;
void Pump_Write(int on) { actual = on; }
int main(void) {
    int failures = 0;
    for (int n = 79; n <= 81; n++) {
        Sample(n);
        PumpTask();
        printf("level=%d, expected=%d, actual=%d\n", n, n >= 80, actual);
        failures += (actual != (n >= 80));
    }
    return failures;
}
