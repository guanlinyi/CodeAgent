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
TEST(Blind01, Limit) {
    const pi_cfg_t cfg{1,1,0,100,0,100};
    pi_state_t s{};
    EXPECT_FLOAT_EQ(pi_step(&s,&cfg,51,1),100);
    EXPECT_FLOAT_EQ(s.i,0);
    EXPECT_FLOAT_EQ(pi_step(&s,&cfg,50,1),100);
    EXPECT_FLOAT_EQ(pi_step(&s,&cfg,0,1),50);
}
TEST(Blind02, Separation) {
    for (unsigned raw : {0xf8u,0xf9u,0xfau}) {
        unsigned sent=0;
        isotp_io_t io{[](void* ctx,const can_frame_t*) -> int {
            ++*static_cast<unsigned*>(ctx);
            return ERR_OK;
        },&sent,0x7e8};
        isotp_t t{};
        isotp_init(&t,&io);
        uint8_t bytes[16]{};
        ASSERT_EQ(isotp_send(&t,bytes,sizeof(bytes),0),ERR_OK);
        can_frame_t fc{};
        fc.id=0x7e0;
        fc.dlc=8;
        fc.data[0]=0x30;
        fc.data[2]=static_cast<uint8_t>(raw);
        isotp_on_frame(&t,&fc,false,1);
        isotp_poll(&t,1);
        isotp_poll(&t,1);
        EXPECT_EQ(sent,2u);
        isotp_poll(&t,2);
        EXPECT_EQ(sent,raw==0xfau ? 2u : 3u);
        isotp_poll(&t,128);
        EXPECT_EQ(sent,3u);
    }
}
TEST(Blind03, Recovery) {
    for (uint32_t start : {500u, UINT32_MAX-1000u}) {
        mode_ctx_t ctx{};
        mode_init(&ctx,start-2u);
        mode_in_t in{start-2u,true,false};
        ASSERT_EQ(mode_step(&ctx,&in),MODE_NORMAL);
        in={start-1u,true,true};
        ASSERT_EQ(mode_step(&ctx,&in),MODE_SAFE);
        in={start,true,false};
        ASSERT_EQ(mode_step(&ctx,&in),MODE_SAFE);
        in.now=start+100u;
        EXPECT_EQ(mode_step(&ctx,&in),MODE_SAFE);
        in.now=start+4999u;
        EXPECT_EQ(mode_step(&ctx,&in),MODE_SAFE);
        in.now=start+5000u;
        EXPECT_EQ(mode_step(&ctx,&in),MODE_NORMAL);
    }
}
TEST(Blind04, Reports) {
    fault_init(nullptr);
    fault_report(FLT_CSN_LOST,true);
    for(int i=0;i<4;++i) fault_report(FLT_CSN_LOST,false);
    EXPECT_TRUE(fault_safe_reaction_active());
    fault_report(FLT_CSN_LOST,false);
    EXPECT_FALSE(fault_safe_reaction_active());
    EXPECT_NE(fault_status(FLT_CSN_LOST)&FAULT_ST_CONFIRMED,0);
    fault_init(nullptr);
}
TEST(Blind05, Average) {
    sens_filter_t f{};
    for(unsigned i=0;i<24;++i) {
        auto result=sensors_filter_push(&f,static_cast<uint16_t>(8000+16*i));
        EXPECT_EQ(result,8000u+8u*i+(i>7?8u*(i-7):0u));
    }
}
TEST(Blind06, Sequence) {
    uint8_t data[8]{};
    uint8_t seq=13;
    e2e_rx_t state{};
    for(int i=0;i<5;++i) {
        e2e_protect(data,&seq);
        EXPECT_EQ(e2e_check(&state,data),E2E_OK);
    }
    EXPECT_EQ(e2e_check(&state,data),E2E_REPEATED);
    seq=4;
    e2e_protect(data,&seq);
    EXPECT_EQ(e2e_check(&state,data),E2E_SKIPPED);
}
TEST(Blind07, Streak) {
    health_monitor_t m{};
    health_monitor_init(&m);
    const auto missing=HEALTH_ALL_TASKS & ~(1u<<HEALTH_CONTROL);
    EXPECT_TRUE(health_monitor_window(&m,missing));
    EXPECT_TRUE(health_monitor_window(&m,HEALTH_ALL_TASKS));
    EXPECT_EQ(m.misses[HEALTH_CONTROL],0);
    EXPECT_TRUE(health_monitor_window(&m,missing));
    EXPECT_FALSE(health_monitor_window(&m,missing));
    EXPECT_FALSE(health_monitor_window(&m,HEALTH_ALL_TASKS));
    EXPECT_EQ(m.misses[HEALTH_CONTROL],0);
    EXPECT_EQ(m.culprit,HEALTH_CONTROL);
}
}
