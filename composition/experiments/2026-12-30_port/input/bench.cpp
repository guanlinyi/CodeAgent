#include "temp_meas.h"
#include "reference.h"
extern "C" __attribute__((noinline)) void success() { for (;;) __asm volatile("wfi"); }
extern "C" __attribute__((noinline)) void failure() { for (;;) __asm volatile("wfi"); }
extern "C" void reset() {
    for (int i = 0; i <= 4095; ++i) {
        float actual = -999.0f;
        int status = SampleAuxTemperature(i, &actual);
        int expected = i < 41 ? 1 : i > 4054 ? 2 : 0;
        if (status != expected) failure();
        if (expected && actual != -999.0f) failure();
        float error = actual - reference[i];
        if (!(error >= -0.02f && error <= 0.02f)) failure();
    }
    float untouched = 73;
    if (SampleAuxTemperature(-1, &untouched) != -1 ||
        SampleAuxTemperature(4096, &untouched) != -1 ||
        SampleAuxTemperature(1000, nullptr) != -1 || untouched != 73) failure();
    success();
}
__attribute__((section(".vectors"),used))
const unsigned vectors[] = { 0x20005000, (unsigned)reset };
