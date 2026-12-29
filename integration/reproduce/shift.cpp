// Host-only invariants. No CAN, actuator or ESP32 code is linked.
#include <cassert>
#include <cstdio>
int main() {
    ManualProfile manual;
    SensorData data{299,0};
    assert(!manual.should_downshift(GearboxGear::First,&data));
    assert(manual.should_downshift(GearboxGear::Second,&data));
    data.input_rpm=300;
    assert(!manual.should_downshift(GearboxGear::Second,&data));
    data={299,1};
    assert(!manual.should_downshift(GearboxGear::Second,&data));
    data={4800,200};
    assert(!manual.should_upshift(GearboxGear::Third,&data));
    GearboxGear gears[] = {GearboxGear::First, GearboxGear::Second, GearboxGear::Third,
        GearboxGear::Fourth, GearboxGear::Fifth, GearboxGear::Reverse_First, GearboxGear::Reverse_Second};
    for(int i=0; i<7; ++i) assert(gear_to_idx_lookup(gears[i]) == i+1);
    assert(gear_to_idx_lookup(GearboxGear::Park) == 0);
    assert(gear_to_idx_lookup(GearboxGear::Neutral) == 0);
    assert(gear_to_idx_lookup(GearboxGear::SignalNotAvailable) == 0);
    assert(!is_shifter_in_valid_drive_pos(ShifterPosition::P));
    assert(!is_shifter_in_valid_drive_pos(ShifterPosition::P_R));
    assert(!is_shifter_in_valid_drive_pos(ShifterPosition::R_N));
    assert(!is_shifter_in_valid_drive_pos(ShifterPosition::N));
    GearChange up[] = {GearChange::_1_2, GearChange::_2_3, GearChange::_3_4, GearChange::_4_5};
    GearChange down[] = {GearChange::_2_1, GearChange::_3_2, GearChange::_4_3, GearChange::_5_4};
    for (int i=0; i<4; ++i) {
        assert(fwd_gearchange_egs_map_lookup_idx(up[i]) == i);
        assert(fwd_gearchange_egs_map_lookup_idx(down[i]) == i+4);
        assert(get_clutch_to_apply(up[i]) != get_clutch_to_release(up[i]));
        assert(get_clutch_to_apply(up[i]) == get_clutch_to_release(down[i]));
        assert(get_clutch_to_release(up[i]) == get_clutch_to_apply(down[i]));
        std::printf("%d <-> %d OK\n", i+1, i+2);
    }
    assert(fwd_gearchange_egs_map_lookup_idx(GearChange::_IDLE) == 0xff);
    assert(fwd_gearchange_egs_map_lookup_idx(static_cast<GearChange>(9)) == 0xff);
}
