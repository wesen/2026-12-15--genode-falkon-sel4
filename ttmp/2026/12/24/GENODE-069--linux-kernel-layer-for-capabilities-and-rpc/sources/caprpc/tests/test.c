// SPDX-License-Identifier: GPL-2.0-only
#include "context.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#ifdef NDEBUG
#error Build the tests with assertions enabled
#endif

static void charge_cases(void)
{
    struct budget b;
    budget_init(&b, 0, 10000, 1000);
    assert(!budget_charge(&b, 0, 0, 100, 100));
    assert(!budget_charge(&b, 1, 100, 250, 150));
    assert(!budget_charge(&b, 2, 250, 450, 200));
    assert(remaining(&b) == 550 && b.total == 450);
    assert(!budget_charge(&b, 0, 9950, 10080, 130));
    assert(b.spent == 80 && b.windows == 1 && b.total == 580);
    assert(!budget_charge(&b, 0, 10080, 11080, 1000));
    assert(b.overrun == 80 && !remaining(&b));
    assert(budget_charge(&b, 0, 0, 1, 1) == EINVAL);
    assert(!budget_charge(&b, 1, 100000, 100001, 1));
    assert(b.spent == 1 && b.windows == 10 && b.overrun == 80);

    /* Exhaustively compare constant-time splitting against a tick oracle
     * for spans where CPU == wall. Include zero quota, exact boundaries,
     * long gaps and multiple replenishments within one interval. */
    for (unsigned q = 0; q <= 11; q++)
        for (unsigned start = 0; start < 24; start++)
            for (unsigned stop = start; stop < 93; stop++) {
                uint64_t spent = 0, over = 0;
                budget_init(&b, 0, 11, q);
                assert(!budget_charge(&b, 0, start, stop, stop - start));
                for (unsigned t = start; t < stop; t++) {
                    if (++spent > q)
                        over++;
                    if ((t + 1) % 11 == 0)
                        spent = 0;
                }
                assert(over == b.overrun && b.spent == spent);
                assert(b.total == stop - start && b.windows == stop / 11);
                budget_init(&b, 0, 11, q);
                uint64_t actual = (stop - start) / 3;
                assert(!budget_charge(&b, 1, start, stop, actual));
                assert(b.total == actual && b.overrun <= actual);
                if (!q)
                    assert(b.overrun == actual);
            }
}
static void transfer(struct context *c, struct scheduler *s, unsigned from, unsigned to,
                     uint64_t id)
{
    struct record *r = &s->role[to];
    int reply = to < from;
    assert(!ctx_offer(c, r, from, to, id, reply, 200, 500));
    uint64_t serial = c->serial;
    assert(c->phase == OFFERED && c->holder == MEMBERS);
    assert(ctx_offer(c, r, from, to, id, reply, 200, 500) == EBUSY);
    assert(ctx_accept(c, r, to, id, reply, serial + 1, 201) == ESTALE);
    assert(ctx_accept(c, r, to, id + 1, reply, serial, 201) == ESTALE);
    assert(ctx_accept(c, r, to, id, !reply, serial, 201) == ESTALE);
    assert(!ctx_accept(c, r, to, id, reply, serial, 201));
    assert(!r->hint.ticket && c->holder == to && c->level == to);
    assert(ctx_accept(c, r, to, id, reply, serial, 201) == ESTALE);
}
static void ownership(void)
{
    struct context c;
    struct scheduler s = {0};
    ctx_init(&c, 0, 10000, 1000);
    assert(!ctx_begin(&c, 1, 5000));
    assert(ctx_offer(&c, &s.role[0], 0, 0, 1, 0, 0, 100) == EDEADLK);
    assert(ctx_offer(&c, &s.role[0], 0, 9, 1, 0, 0, 100) == EOVERFLOW);
    assert(!budget_charge(&c.b, 0, 0, 100, 100));
    for (unsigned i = 1; i <= MAX_DEPTH; i++)
        transfer(&c, &s, i - 1, i, 1);
    assert(ctx_offer(&c, &s.role[0], MAX_DEPTH, 0, 1, 1, 400, 500) == ESTALE);
    assert(ctx_begin(&c, 2, 9000) == EBUSY);
    for (unsigned i = MAX_DEPTH; i > 0; i--)
        transfer(&c, &s, i, i - 1, 1);
    assert(remaining(&c.b) == 900 && c.returns == MAX_DEPTH);
    assert(ctx_begin(&c, 1, 9000) == ESTALE);
    assert(!ctx_begin(&c, 2, 550));
    assert(!ctx_offer(&c, &s.role[1], 0, 1, 2, 0, 450, 1000));
    assert(ctx_accept(&c, &s.role[1], 1, 2, 0, c.serial, 550) == ETIMEDOUT);
    assert(!ctx_cancel(&c, &s, 2));
    assert(!s.role[1].hint.ticket && ctx_cancel(&c, &s, 2) == ESTALE);
    assert(ctx_accept(&c, &s.role[1], 1, 2, 0, c.serial, 551) == ESTALE);
    assert(c.holder == MEMBERS && c.phase == CANCELLED);
}
static void decisions(void)
{
    struct options o = {
        .slice_ns = 500, .quota_ns = 1000, .depth = 2, .policy = DONATE, .has_probe = 1};
    struct record r = {.hint = {.src = 0,
                                .dst = 1,
                                .root = ROOT_ID,
                                .available = 250,
                                .ticket = 1,
                                .call = 1,
                                .valid_to = 3000,
                                .window_end = 2000}};
    unsigned credits = BURST;
    rpc_u64 slice;
#define ACTION(t) decide(&o, &r, 1, t, &credits, &slice)
    assert(ACTION(1250) == FRONT && slice == 250);
    assert(ACTION(1251) == NORMAL && credits == BURST - 1);
    r.hint.ticket++;
    assert(ACTION(1999) == FRONT && slice == 1);
    r.hint.ticket++;
    assert(ACTION(2000) == EMPTY && slice == 500);
    r.hint.ticket++;
    r.hint.available = 0;
    assert(ACTION(1000) == EMPTY && r.empty == 2);
    r.hint.ticket++;
    assert(ACTION(3000) == EXPIRED);
    r.hint.ticket++;
    r.hint.src = 2;
    assert(ACTION(0) == INVALID);
    r.hint.reply = 1;
    r.hint.ticket++;
    o.policy = SHADOW;
    assert(ACTION(0) == FRONT && slice == 500 && r.empty == 3);
    o.policy = HEAD;
    r.hint.ticket++;
    assert(ACTION(0) == FRONT && credits == 0);
    r.hint.ticket++;
    assert(ACTION(0) == NO_CREDIT);
    r.hint.ticket++;
    o.policy = FIFO;
    assert(ACTION(0) == NORMAL && !credits);
    assert(r.front == 4 && r.limited == 1 && r.invalid == 1);
#undef ACTION
}
int main(void)
{
    charge_cases();
    ownership();
    decisions();
    puts("PASS: accounting, nested ownership, deadline, cancellation, enqueue policy");
    return 0;
}
