#pragma once
#ifdef __cplusplus
extern "C" {
#endif
int magnitude(int rpm);
int alarm(int rpm);
int to_rpm(int ticks);
#ifdef __cplusplus
}
#endif
