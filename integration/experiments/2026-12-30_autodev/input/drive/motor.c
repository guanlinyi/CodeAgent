#include "motor.h"
int magnitude(int rpm) { return rpm < 0 ? -rpm : rpm; }
int alarm(int rpm) { return rpm <= 500 ? 10 : rpm > 1500 ? 30 : 20; }
int to_rpm(int ticks) { return ticks * 50; }
