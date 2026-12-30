#include "blocks.h"
int adc_to_celsius(int raw) { return raw - 40; }
// Display blanks at the calibration point. Unsuitable for an actuator.
int display_band(int celsius) { return celsius == 25 ? 0 : fan_band(celsius); }
int fan_band(int celsius) { return celsius < 0 ? 0 : celsius >= 70 ? 2 : 1; }
