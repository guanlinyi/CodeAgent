#include <gtest/gtest.h>
#include <cstdint>
extern "C" {
#include "thermal.h"
#include "errors.h"
#include "isotp.h"
#include "mode.h"
#include "faultmgr.h"
#include "sensors.h"
#include "e2e.h"
#include "health.h"
}
namespace {
TEST(V01, Staging) {
    const pi_cfg_t cfg{5,0,0,100,0,100};
    pi_state_t state{};
    for (int k : {9,10,15,20}) {
        const auto cmd = thermal_compute(&state,&cfg,20.0f+k,20,25,0,MODE_NORMAL,1);
        EXPECT_FLOAT_EQ(cmd.pump_pct,5.0f*k);
        EXPECT_FLOAT_EQ(cmd.fan_pct,k<=10 ? 0.0f : 10.0f*(k-10));
    }
}
TEST(V02, WaitFrames) {
    isotp_io_t io{[](void*,const can_frame_t*) -> int {return ERR_OK;},nullptr,0x7e8};
    isotp_t t{};
    isotp_init(&t,&io);
    uint8_t bytes[16]{};
    ASSERT_EQ(isotp_send(&t,bytes,sizeof(bytes),0),ERR_OK);
    can_frame_t fc{};
    fc.id=0x7e0;
    fc.dlc=8;
    fc.data[0]=0x31;
    for (unsigned n=1; n<=10; ++n) {
        isotp_on_frame(&t,&fc,false,n);
        EXPECT_EQ(t.tx_state,ISOTP_TX_WAIT_FC);
        EXPECT_EQ(t.tx_aborts,0);
    }
    isotp_on_frame(&t,&fc,false,11);
    EXPECT_EQ(t.tx_state,ISOTP_TX_IDLE);
    EXPECT_EQ(t.tx_aborts,1);
}
TEST(V03, Startup) {
    mode_ctx_t ctx{};
    mode_init(&ctx,41);
    mode_in_t in{3040,false,false};
    EXPECT_EQ(mode_step(&ctx,&in),MODE_INIT);
    in.now++;
    EXPECT_EQ(mode_step(&ctx,&in),MODE_SAFE);
    mode_init(&ctx,41);
    in.inputs_valid=true;
    EXPECT_EQ(mode_step(&ctx,&in),MODE_NORMAL);
}
TEST(V04, Capacity) {
    fault_init(nullptr);
    fault_report(FLT_VCU_LOST,true);
    uint8_t buf[5]{};
    buf[4]=0xa5;
    EXPECT_EQ(fault_list(FAULT_ST_CONFIRMED,buf,3),0u);
    EXPECT_EQ(fault_list(FAULT_ST_CONFIRMED,buf,4),4u);
    EXPECT_EQ(buf[4],0xa5);
    EXPECT_EQ(fault_list(FAULT_ST_CONFIRMED,buf,5),4u);
    fault_init(nullptr);
}
TEST(V05, Warmup) {
    sens_filter_t f{};
    sensors_filter_reset(&f);
    for(unsigned i=0;i<8;++i) {
        EXPECT_EQ(sensors_filter_push(&f,static_cast<uint16_t>(10000+400*i)),10000+200*i);
    }
}
TEST(V06, RepeatCount) {
    e2e_rx_t rx{};
    uint8_t frame[8]{};
    uint8_t seq=7;
    e2e_protect(frame,&seq);
    ASSERT_EQ(e2e_check(&rx,frame),E2E_OK);
    for(unsigned i=1;i<=257;++i) {
        ASSERT_EQ(e2e_check(&rx,frame),E2E_REPEATED);
        EXPECT_EQ(rx.repeats,i<255 ? i : 255u);
    }
    e2e_protect(frame,&seq);
    EXPECT_EQ(e2e_check(&rx,frame),E2E_OK);
    EXPECT_EQ(rx.repeats,0);
}
TEST(V07, Attribution) {
    health_monitor_t m{};
    health_monitor_init(&m);
    const auto a=HEALTH_ALL_TASKS & ~(1u<<HEALTH_DIAG);
    const auto b=HEALTH_ALL_TASKS & ~(1u<<HEALTH_SENSOR);
    EXPECT_TRUE(health_monitor_window(&m,a));
    EXPECT_FALSE(health_monitor_window(&m,a));
    EXPECT_EQ(m.culprit,HEALTH_DIAG);
    EXPECT_FALSE(health_monitor_window(&m,b));
    EXPECT_FALSE(health_monitor_window(&m,b));
    EXPECT_EQ(m.culprit,HEALTH_DIAG);
}
}
