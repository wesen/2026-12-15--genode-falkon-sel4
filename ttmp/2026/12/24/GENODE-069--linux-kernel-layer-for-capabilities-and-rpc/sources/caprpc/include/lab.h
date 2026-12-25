/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef CAPRPC_LAB_H
#define CAPRPC_LAB_H
#include "context.h"
#include <stdatomic.h>
#include <sys/types.h>

enum transport { SLOT, PACKET, DEVICE };
struct config {
    struct options sched;
    enum transport kind;
    int trace, probe, detach, kill_role, stall_role;
    unsigned warm, samples, timeout_ms, run_seconds;
    unsigned work_ns;
    uint64_t period_ns;
    const char *raw, *object;
};
struct channel {
    _Alignas(64) _Atomic unsigned turn;
    uint32_t payload;
    int fd[2];
    uint64_t handle[2];
};
struct shared {
    struct channel channels[MAX_DEPTH];
    struct context ctx;
    _Atomic unsigned gate, ready, stop, detach, probe_ready;
    _Atomic uint64_t deadline;
    uint64_t max_gap, progress, elapsed;
    uint64_t cpu_used[MEMBERS];
    uint64_t ns[];
};
struct lab {
    struct config cfg;
    struct shared *m;
    struct scheduler *s;
    pid_t parent;
    uint32_t result;
    uint64_t reply;
};
uint64_t now_ns(void);
uint64_t cpu_ns(void);
int futex_wait(_Atomic unsigned *, unsigned);
void wake(_Atomic unsigned *, int);
int channels_init(struct lab *);
void channels_select(struct lab *, int);
_Noreturn void worker(struct lab *, unsigned);
const char *policy_name(unsigned p);
int report(struct lab *);
#endif
