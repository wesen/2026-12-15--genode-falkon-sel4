/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef CAPRPC_POLICY_H
#define CAPRPC_POLICY_H
/* Same layout in the launcher, the BPF VM, and the host policy tests.
 * No libc types, pointers, or architecture-dependent long fields. */
typedef unsigned long long rpc_u64;
typedef unsigned int rpc_u32;

#define MAX_DEPTH 8
#define PROBE (MAX_DEPTH + 1)
#define MEMBERS (PROBE + 1)
#define BURST 4
#define ROOT_ID 1
#define RPC_NAME "caprpc"
enum policy { FAIR, TRACKED, FIFO, HEAD, SHADOW, DONATE };
enum action { NORMAL, INVALID, EXPIRED, NO_CREDIT, EMPTY, FRONT };

struct hint {
    rpc_u64 ticket; /* nonzero, published last, cleared at acceptance */
    rpc_u64 call;
    rpc_u64 valid_to;
    rpc_u64 window_end;
    rpc_u64 available;
    rpc_u32 src, dst, root, reply;
};
struct options {
    rpc_u64 slice_ns, quota_ns;
    rpc_u32 policy, depth, cpu, has_probe;
};
struct record {
    struct hint hint;
    rpc_u64 last, enqueues, wakes, candidates, front, short_slice;
    rpc_u64 empty, expired, invalid, limited;
    rpc_u64 runs, stops, entered, selected_ns, clock_errors;
    rpc_u64 birth;
    rpc_u32 tid, reserved;
};
struct scheduler {
    struct options cfg;
    struct record role[MEMBERS];
    rpc_u64 waiting_ticket;
    rpc_u64 opportunities, adjacent, preempted, wrong_cpu;
    rpc_u32 waiting_src, waiting_dst, observe_next, credits;
    rpc_u32 tracing, trace_from, trace_to, trace_pending;
    rpc_u64 switches, direct, interrupted, trace_errors;
};

/* Sampled on the wakeup path. FIFO still collects the same hint counters.
 * A spent or stale hint never stops a task from making ordinary progress. */
static __attribute__((always_inline)) inline enum action decide(const struct options *o,
                                                                struct record *r, rpc_u32 role,
                                                                rpc_u64 now, rpc_u32 *credits,
                                                                rpc_u64 *slice)
{
    const struct hint *h = &r->hint;
    rpc_u64 ticket = *(volatile const rpc_u64 *)&h->ticket;
    *slice = o->slice_ns;
    if (!ticket || ticket <= r->last)
        return NORMAL;
    r->last = ticket;
    if (role > o->depth || h->dst != role || h->src > o->depth || h->root != ROOT_ID || !h->call ||
        h->available > o->quota_ns || (h->reply ? h->src != role + 1 : h->src + 1 != role)) {
        r->invalid++;
        return INVALID;
    }
    if (now >= h->valid_to) {
        r->expired++;
        return EXPIRED;
    }
    r->candidates++;
    if (o->policy <= FIFO)
        return NORMAL;
    int empty = now >= h->window_end || h->available == 0;
    if (empty)
        r->empty++;
    if (o->policy == DONATE && empty)
        return EMPTY;
    if (o->has_probe) {
        if (!*credits) {
            r->limited++;
            return NO_CREDIT;
        }
        --*credits;
    }
    if (o->policy == DONATE) {
        rpc_u64 left = h->window_end - now;
        rpc_u64 avail = h->available < left ? h->available : left;
        if (avail < *slice) {
            *slice = avail;
            r->short_slice++;
        }
    }
    r->front++;
    return FRONT;
}
#endif
