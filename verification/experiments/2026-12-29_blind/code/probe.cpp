#include <gtest/gtest.h>
#include "health.h"
#include "mode.h"
#include "thermal.h"
#include "faultmgr.h"
#include "e2e.h"
#include "sensors.h"
#include "isotp.h"
#include "btms_com.h"

TEST(Probe, SignedClockDelta){
  for(uint32_t base : {uint32_t(7), UINT32_MAX-2000u}){
    mode_ctx_t m{}; mode_init(&m,base);
    auto step=[&](uint32_t d,bool bad){
      mode_in_t input{base+d,true,bad};
      return mode_step(&m,&input);};
    ASSERT_EQ(step(0,false),MODE_NORMAL);
    ASSERT_EQ(step(1,true),MODE_SAFE);
    ASSERT_EQ(step(2,false),MODE_SAFE);
    EXPECT_EQ(step(3,false),MODE_SAFE);
    EXPECT_EQ(step(5001,false),MODE_SAFE);
    EXPECT_EQ(step(5002,false),MODE_NORMAL);
  }
}
TEST(Probe, HealthConsecutive){
  health_monitor_t m{};health_monitor_init(&m);
  const uint32_t all=~0u, gap=all & ~(1u<<HEALTH_CONTROL);
  EXPECT_TRUE(health_monitor_window(&m,gap));
  EXPECT_TRUE(health_monitor_window(&m,all));
  ASSERT_TRUE(health_monitor_window(&m,gap));
  ASSERT_FALSE(health_monitor_window(&m,gap));
  EXPECT_FALSE(health_monitor_window(&m,all));
  EXPECT_EQ(m.misses[HEALTH_CONTROL],0u);
  EXPECT_EQ(m.culprit,HEALTH_CONTROL);
}
TEST(Probe, GoodSamplesCountFromOne){
  for(int id=0;id<FLT_COUNT;++id){
    fault_init(nullptr);
    auto f=static_cast<fault_id_t>(id);
    if (!g_fault_cfg[id].safe_reaction)continue;
    for(int i=1;i<=g_fault_cfg[id].fail_at;++i){
      fault_report(f,true);EXPECT_EQ(fault_safe_reaction_active(),i==g_fault_cfg[id].fail_at);}
    for(int i=1;i<=-g_fault_cfg[id].pass_at;++i){
      fault_report(f,false);EXPECT_EQ(fault_safe_reaction_active(),i< -g_fault_cfg[id].pass_at)<<id;}
  }
}
TEST(Probe, RollingWindow){
  sens_filter_t f{};sensors_filter_reset(&f);
  uint32_t sum=0;
  for(unsigned i=0;i<37;++i){
    auto sample=[](unsigned n){return 501u+(n*113u)%2000u;};
    sum+=sample(i);
    if(i>=8)sum-=sample(i-8);
    EXPECT_EQ(sensors_filter_push(&f,sample(i)),sum/std::min(8u,i+1))<<i;
  }
}
TEST(Probe, Sequence16){
  e2e_rx_t st{}; uint8_t buf[8]={}, seq=13;
  for(int i=0;i<36;++i){
    e2e_protect(buf,&seq);
    EXPECT_EQ(e2e_check(&st,buf),E2E_OK)<<i;
  }
}
TEST(Probe, SeparationTime){
  for(int code : {0,1,127,128,240,241,248,249,250,255}){
    isotp_t t{};isotp_io_t io{};
    io.send=[](void*, const can_frame_t*){return 0;};
    isotp_init(&t,&io);uint8_t response[30]={};
    ASSERT_EQ(isotp_send(&t,response,sizeof(response),0),0);
    can_frame_t frame{};frame.dlc=8;frame.data[0]=0x30;frame.data[2]=code;
    isotp_on_frame(&t,&frame,false,1);
    int delay=code<128? code : (code>=241 && code<=249 ? 1:127);
    EXPECT_EQ(t.tx_st_min_ms,delay)<<code;
    isotp_poll(&t,2);
    if(delay>0){
      uint16_t before=t.tx_count;
      isotp_poll(&t,2+delay-1); EXPECT_EQ(t.tx_count,before);
      isotp_poll(&t,2+delay); EXPECT_GT(t.tx_count,before)<<code;
    }
  }
}
TEST(Probe, MirrorPi){
  pi_cfg_t cfg{1.f,1.f,0.f,100.f,0.f,100.f};
  for(float delta : {24.f,25.f,26.f}){
    pi_state_t up{},down{};up.i=down.i=50.f;
    float high=pi_step(&up,&cfg,delta,1.f),low=pi_step(&down,&cfg,-delta,1.f);
    EXPECT_FLOAT_EQ(high+low,100.f);
    EXPECT_FLOAT_EQ(up.i+down.i,100.f)<<delta;
  }
}
TEST(Probe, CoolingSafePriority){
  pi_state_t p{};p.i=29.f;
  auto v=thermal_compute(&p,&g_thermal_pi_cfg,30,30,25,VCU_CMD_VCU_COOLING_MODE_VAL_STANDBY,MODE_SAFE,.1f);
  EXPECT_FLOAT_EQ(v.pump_pct,100);EXPECT_FLOAT_EQ(v.fan_pct,100);EXPECT_FLOAT_EQ(p.i,29);
}
