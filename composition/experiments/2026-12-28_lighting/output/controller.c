#include "rtwtypes.h"
uint8 extra;
#include "atoms.h"
#include <string.h>
static Instance seed_200;
static uint8 tick_200(Instance *s) {return step_3(s,3);}
static void warm(void) {
  step_3(&seed_200,0);
  for(int i=0;i<21;i++) tick_200(&seed_200);
}
#include "extension.h"
#include <string.h>
#include "policy.h"
#include "atoms.h"
typedef struct {
    uint8 (*step)(Instance *,uint8);
    uint8 mode, mask, pulses;
} Recipe;
#include "bindings.inc"
#define N (sizeof recipes / sizeof recipes[0])
static Instance start[N], current;
static uint8 previous, last[4], on, remaining;
static int active;
int policy_init(void) {
    active=-1;
    previous=0;
    memset(last,255,sizeof last);
    memset(start,0,sizeof start);
    /* Cache the first lit state once. No catch-up loop in the periodic task. */
    for(unsigned i=0;i<N;i++) {
        const Recipe *r=&recipes[i];
        r->step(&start[i],0);
        unsigned budget=100;
        while(!r->step(&start[i],r->mode))
            if(!--budget) return 0;
    }
    return 1;
}
static void begin(int i) {
    active=i;
    current=start[i];
    remaining=recipes[i].pulses;
    on=1;
}
uint8 policy_step(uint8 events,uint8 sw,uint8 hazard,
                  const uint8 commands[4],const uint8 legacy[8],uint8 applied[8]) {
    uint8 rising=events & ~previous;
    previous=events;
    int level=-1, edge=-1, edges=0;
    for(unsigned i=0;i<N;i++) {
        const Recipe *r=&recipes[i];
        if(!r->pulses && (events&r->mask)) level=(int)i;
        if(r->pulses && (rising&r->mask)) {edge=(int)i; edges++;}
    }
    int busy=sw||hazard;
    for(int j=0;j<4;j++) busy|=commands[j]|legacy[j];
    int old=active;
    if(level>=0) {
        if(active!=level) begin(level);
    } else if(busy || (active>=0 && !recipes[active].pulses)) {
        active=-1;
    } else if(active<0 && edges==1) {
        begin(edge);
    }
    if(active>=0 && active==old) {
        const Recipe *r=&recipes[active];
        uint8 next=r->step(&current,r->mode);
        if(remaining && on && !next && --remaining==0) active=-1;
        on=next;
    }
    memcpy(applied,legacy,8);
    if(active>=0) memset(applied,on,6);
    uint8 ext=extension(active<0 ? 0 : recipes[active].mask,sw,hazard,commands,applied);
    if(ext) {
        applied[4]=applied[0]||applied[2];
        applied[5]=applied[1]||applied[3];
    }
    for(int j=0;j<4;j++) {
        if(last[j]!=applied[j]) drivers[j](applied[j]);
        last[j]=applied[j];
    }
    return ext ? 8 : active<0 ? 0 : recipes[active].mask;
}

void prepare_extension(void){warm();}
