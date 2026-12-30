#include "motor.h"
#include <stdio.h>
#if __has_include("speed_status.h")
#include "speed_status.h"
#endif
int main(void) {
    if (to_rpm(40) != 2000 || alarm(500) != 10) return 1;
#if __has_include("speed_status.h")
    if (speed_status(10) != 10 || speed_status(30) != 20 || speed_status(31) != 30) return 1;
#endif
    puts("Test motor passed.\nAll tests passed");
}
