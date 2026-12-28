static const Recipe recipes[] = {
    {step_3,1,1,2},
    {step_3,1,2,1},
    {step_3,3,4,0},
};
static void (*const drivers[4])(uint8) = {emit_0, emit_1, emit_2, emit_3};
