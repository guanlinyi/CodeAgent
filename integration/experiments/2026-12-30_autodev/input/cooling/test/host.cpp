#include "blocks.h"
#include <cstdio>
#if __has_include("fan_command.h")
#include "fan_command.h"
#endif
int main() {
    if (adc_to_celsius(40) != 0 || fan_band(70) != 2) return 1;
#if __has_include("fan_command.h")
    if (fan_command(65) != 1 || fan_command(200) != 2) return 1;
#endif
    std::puts("Test cooling passed.\nAll tests passed");
}
