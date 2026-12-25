// SPDX-License-Identifier: GPL-2.0-only
#include "context.h"
#include <errno.h>
#include <string.h>

void budget_init(struct budget *b, uint64_t now, uint64_t period, uint64_t quota)
{
    *b = (struct budget){.start = now, .period = period, .quota = quota};
}
uint64_t remaining(const struct budget *b)
{
    return b->spent < b->quota ? b->quota - b->spent : 0;
}
static void add(struct budget *b, uint64_t cpu)
{
    uint64_t left = remaining(b);
    if (cpu > left)
        b->overrun += cpu - left;
    b->spent += cpu;
}
static void advance(struct budget *b, uint64_t time)
{
    uint64_t n = (time - b->start) / b->period;
    if (n) {
        b->windows += n;
        b->start += n * b->period;
        b->spent = 0;
    }
}

/* The CPU clock supplies total cost. For a straddling interval the wall
 * samples do not reveal exactly when preemption occurred. Distribute the
 * measured cost in proportion to overlap, conserving the exact total.
 * Complete middle periods are aggregated in constant time. */
int budget_charge(struct budget *b, unsigned role, uint64_t start, uint64_t stop, uint64_t cpu)
{
    if (role > MAX_DEPTH || !b->period || b->quota > b->period || stop < start ||
        start < b->start || UINT64_MAX - b->total < cpu)
        return EINVAL;
    advance(b, start);
    b->total += cpu;
    b->by_role[role] += cpu;
    uint64_t wall = stop - start;
    if (cpu > wall)
        b->clock_clamps++;
    uint64_t phase = start - b->start;
    uint64_t first = b->period - phase;
    if (wall < first) {
        add(b, cpu);
        return 0;
    }
    b->crossing++;
    uint64_t share = (__uint128_t)cpu * first / wall;
    add(b, share);
    uint64_t n = (wall - first) / b->period;
    if (n) {
        uint64_t middle = (__uint128_t)cpu * (first + n * b->period) / wall - share;
        if ((__uint128_t)n * b->quota < middle)
            b->overrun += middle - n * b->quota;
        share += middle;
    }
    advance(b, stop);
    add(b, cpu - share);
    return 0;
}
void ctx_init(struct context *c, uint64_t now, uint64_t period, uint64_t quota)
{
    memset(c, 0, sizeof *c);
    budget_init(&c->b, now, period, quota);
}
int ctx_begin(struct context *c, uint64_t call, uint64_t deadline)
{
    if (c->phase != HELD || c->holder || c->level)
        return EBUSY;
    if (!call || call <= c->call)
        return ESTALE;
    c->call = call;
    c->until = deadline;
    return 0;
}
int ctx_offer(struct context *c, struct record *r, unsigned from, unsigned to, uint64_t id,
              bool reply, uint64_t now, uint64_t ttl)
{
    if (c->phase != HELD || c->holder != from)
        return EBUSY;
    if (!id || id != c->call || c->serial == UINT64_MAX)
        return ESTALE;
    if (now >= c->until)
        return ETIMEDOUT;
    if (from > MAX_DEPTH || to > MAX_DEPTH)
        return EOVERFLOW;
    if (reply) {
        if (!c->level)
            return EPROTO;
        struct frame *f = &c->stack[c->level - 1];
        if (f->caller != to || f->target != from || f->id != id)
            return ESTALE;
    } else {
        if (to != from + 1 || c->level != from)
            return EDEADLK;
    }
    if (now < c->b.start)
        return EINVAL;
    advance(&c->b, now);
    c->offer = (struct hint){.root = ROOT_ID,
                             .src = from,
                             .dst = to,
                             .reply = reply,
                             .call = id,
                             .valid_to = ttl < c->until - now ? now + ttl : c->until,
                             .window_end = c->b.start + c->b.period,
                             .available = remaining(&c->b)};
    c->phase = OFFERED;
    c->holder = MEMBERS;
    c->offers++;
    r->hint = c->offer;
    c->offer.ticket = ++c->serial;
    __atomic_store_n(&r->hint.ticket, c->serial, __ATOMIC_RELEASE);
    return 0;
}
int ctx_accept(struct context *c, struct record *r, unsigned role, uint64_t id, bool reply,
               uint64_t ticket, uint64_t now)
{
    const struct hint *h = &c->offer;
    if (c->phase != OFFERED || h->dst != role || h->call != id || h->reply != reply || !ticket ||
        ticket != h->ticket || __atomic_load_n(&r->hint.ticket, __ATOMIC_ACQUIRE) != ticket)
        return ESTALE;
    if (now >= c->until)
        return ETIMEDOUT;
    if (reply) {
        c->level--;
        c->returns++;
    } else {
        c->stack[c->level++] = (struct frame){id, h->src, role};
    }
    c->holder = role;
    c->phase = HELD;
    c->accepts++;
    __atomic_store_n(&r->hint.ticket, 0, __ATOMIC_RELEASE);
    return 0;
}
/* Supervisor only, after workers have quiesced. No late reply may spend. */
int ctx_cancel(struct context *c, struct scheduler *s, uint64_t id)
{
    if (c->phase == CANCELLED || !id || c->call != id)
        return ESTALE;
    c->phase = CANCELLED;
    c->holder = MEMBERS;
    c->level = 0;
    for (unsigned i = 0; i < MEMBERS; i++)
        __atomic_store_n(&s->role[i].hint.ticket, 0, __ATOMIC_RELEASE);
    return 0;
}
