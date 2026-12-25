// SPDX-License-Identifier: GPL-2.0-only
/* Host-call the same four callback bodies with a fake task and mock helpers.
 * ABI relocation, kernel scheduling and verifier behavior require QEMU. */
#include <assert.h>
#include <stdio.h>
#include "policy.h"
static struct scheduler st;
static rpc_u64 tick, last_flags, last_slice;
static unsigned cpu, inserted;
static void *sim_lookup(void *, const void *);
static rpc_u64 sim_clock(void)
{
    return ++tick;
}
static unsigned sim_cpu(void)
{
    return cpu;
}
#define CAPRPC_SIM
#include "../bpf/caprpc.bpf.c"
static void *sim_lookup(void *map, const void *key)
{
    static rpc_u32 idx;
    if (map == &state)
        return &st;
    assert(map == &members);
    for (idx = 0; idx < MEMBERS; idx++)
        if (st.role[idx].tid == *(const unsigned *)key)
            return &idx;
    return NULL;
}
void scx_bpf_dsq_insert(struct task_struct *p, u64 q, u64 slice, u64 flags)
{
    assert(p && q == SCX_DSQ_LOCAL);
    last_flags = flags;
    last_slice = slice;
    inserted++;
}
int main(void)
{
    struct task_struct a = {.pid = 32, .start_boottime = 101};
    struct task_struct b = {.pid = 33, .start_boottime = 102};
    struct task_struct probe_task = {.pid = 34, .start_boottime = 103};
    u64 ac[] = {(u64)&a, 0}, bc[] = {(u64)&b, SCX_ENQ_WAKEUP}, pc[] = {(u64)&probe_task, 0};
    st.cfg = (struct options){
        .depth = 1, .policy = DONATE, .slice_ns = 500, .quota_ns = 1000, .has_probe = 1};
    st.tracing = 1;
    st.role[0].tid = a.pid;
    st.role[1].tid = b.pid;
    st.role[PROBE].tid = probe_task.pid;
    assert(rpc_select(ac) == 0);
    rpc_running(pc);
    assert(st.credits == BURST);
    rpc_stopping(pc);
    rpc_running(ac);
    st.role[1].hint = (struct hint){.ticket = 1,
                                    .src = 0,
                                    .dst = 1,
                                    .call = 1,
                                    .root = ROOT_ID,
                                    .available = 249,
                                    .window_end = 800,
                                    .valid_to = 700};
    rpc_enqueue(bc);
    assert(inserted == 1 && (last_flags & SCX_ENQ_HEAD) && last_slice == 249);
    rpc_stopping(ac);
    rpc_running(bc);
    u64 sw[] = {0, (u64)&a, (u64)&b, 1};
    rpc_switch(sw);
    assert(st.direct == 1 && st.switches == 1);
    st.trace_pending = 1;
    sw[2] = (u64)&probe_task;
    rpc_switch(sw);
    assert(st.direct == 1 && st.switches == 2);
    assert(st.opportunities == 1 && st.adjacent == 1 && st.role[0].selected_ns);
    rpc_stopping(bc);
    rpc_enqueue(bc); /* duplicate */
    assert(inserted == 2 && !(last_flags & SCX_ENQ_HEAD));
    st.role[1].hint.ticket = 2;
    st.role[1].hint.available = 0;
    rpc_enqueue(bc);
    assert(!(last_flags & SCX_ENQ_HEAD) && st.role[1].empty == 1);
    st.role[1].hint.ticket = 3;
    st.role[1].hint.available = 200;
    b.start_boottime++;
    rpc_enqueue(bc); /* stale identity */
    assert(!(last_flags & SCX_ENQ_HEAD) && st.role[1].last == 2);
    b.start_boottime--;
    cpu = 1;
    rpc_enqueue(bc);
    assert(st.wrong_cpu && !(last_flags & SCX_ENQ_HEAD));
    assert(rpc_ops.flags == SCX_OPS_SWITCH_PARTIAL);
    puts("PASS: host callback simulation, budget gating, duplicate, identity, CPU");
}
