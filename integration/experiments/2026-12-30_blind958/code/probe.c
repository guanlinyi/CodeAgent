#include "inverter_dbc.h"
#include <stdio.h>
#include <string.h>

int main(void) {
    struct inverter_dbc_rl_amk_actual_1_t status = {.rl_status_error=1};
    uint8_t payload[8], expected[8]={0,2};
    // DBC bit 9, Intel order. All other fields are zero.
    if (inverter_dbc_rl_amk_actual_1_pack(payload,&status,8)!=8) return 4;
    // DBC bits 0..15 signed Intel, -123 = 0xff85.
    struct inverter_dbc_fr_amk_actual_2_t temp={0};
    uint8_t input[8]={0x85,0xff};
    if (inverter_dbc_fr_amk_actual_2_unpack(&temp,input,8)!=0) return 4;
    for (int i=0;i<8;i++) printf("%02x",payload[i]);
    printf(" %d\n",(int)temp.fr_temp_motor);
    return (memcmp(expected,payload,8)!=0) + 2*(temp.fr_temp_motor!=-123);
}
