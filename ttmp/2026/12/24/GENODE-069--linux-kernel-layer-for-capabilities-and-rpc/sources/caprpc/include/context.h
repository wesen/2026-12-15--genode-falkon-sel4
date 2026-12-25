/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef CAPRPC_CONTEXT_H
#define CAPRPC_CONTEXT_H
#include "policy.h"
#include <stdint.h>
#include <stdbool.h>

/* Single synchronous chain. Only the current holder may offer the root.
 * While offered it has NO holder. A matching receive commits the move. */
enum phase { HELD, OFFERED, CANCELLED };
struct frame {
    uint64_t id;
    unsigned caller, target;
};
struct budget {
    uint64_t quota, period, start, spent, total, overrun, windows;
    uint64_t by_role[MEMBERS];
    uint64_t crossing, clock_clamps;
};
struct context {
    struct budget b;
    struct frame stack[MAX_DEPTH];
    struct hint offer;
    uint64_t serial, call, until;
    uint64_t offers, accepts, returns;
    unsigned holder, level, phase;
};
struct interval {
    uint64_t wall, cpu;
};
void budget_init(struct budget *, uint64_t, uint64_t, uint64_t);
int budget_charge(struct budget *, unsigned role, uint64_t start, uint64_t stop, uint64_t cpu);
uint64_t remaining(const struct budget *);
void ctx_init(struct context *, uint64_t, uint64_t, uint64_t);
int ctx_begin(struct context *, uint64_t call, uint64_t deadline);
int ctx_offer(struct context *, struct record *, unsigned from, unsigned to, uint64_t id,
              bool reply, uint64_t now, uint64_t ttl);
int ctx_accept(struct context *, struct record *, unsigned role, uint64_t id, bool reply,
               uint64_t ticket, uint64_t now);
int ctx_cancel(struct context *, struct scheduler *, uint64_t);
#endif
