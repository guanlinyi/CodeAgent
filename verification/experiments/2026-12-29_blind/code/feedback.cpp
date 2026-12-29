// Post-reveal properties. Never count these towards the blind score.
#include <gtest/gtest.h>
#include <cstdint>
extern "C" {
#include "faultmgr.h"
#include "health.h"
#include "e2e.h"
}

TEST(Feedback, RecordsAreWholeAndMaximal) {
    fault_init(nullptr);
    fault_report(FLT_VCU_LOST, true);
    unsigned char data[2 * FAULT_RECORD_LEN + 1]{};
    for (size_t cap = 0; cap < sizeof(data); ++cap) {
        data[cap] = 0xec;
        const size_t written = fault_list(FAULT_ST_CONFIRMED, data, cap);
        EXPECT_EQ(written, cap >= FAULT_RECORD_LEN ? FAULT_RECORD_LEN : 0u);
        EXPECT_EQ(data[cap], 0xec);
    }
    fault_init(nullptr);
}

TEST(Feedback, RepeatsSaturateForEverySequence) {
    for (unsigned start = 0; start < 16; ++start) {
        e2e_rx_t state{};
        uint8_t message[8]{};
        uint8_t seq = start;
        e2e_protect(message, &seq);
        ASSERT_EQ(e2e_check(&state, message), E2E_OK);
        for (unsigned n = 0; n < 2 * UINT8_MAX; ++n) {
            unsigned prev = state.repeats;
            ASSERT_EQ(e2e_check(&state, message), E2E_REPEATED);
            ASSERT_EQ(state.repeats, prev + (prev < UINT8_MAX));
        }
    }
}

TEST(Feedback, FirstCauseSurvivesLaterFailures) {
    for (unsigned first = 0; first < HEALTH_TASK_COUNT; ++first) {
        for (unsigned later = 0; later < HEALTH_TASK_COUNT; ++later) {
            health_monitor_t monitor{};
            health_monitor_init(&monitor);
            for (unsigned task : {first, later}) {
                for (unsigned i = 0; i < HEALTH_MAX_MISSED_WINDOWS; ++i)
                    health_monitor_window(&monitor, HEALTH_ALL_TASKS & ~(1u << task));
                ASSERT_TRUE(monitor.tripped);
                ASSERT_EQ(monitor.culprit, first);
            }
        }
    }
}
