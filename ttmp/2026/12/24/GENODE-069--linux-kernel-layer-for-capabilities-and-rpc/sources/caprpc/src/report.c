// SPDX-License-Identifier: GPL-2.0-only
#include "lab.h"
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include <sys/utsname.h>

const char *policy_name(unsigned p)
{
    static const char *const names[] = {"fair", "tracked", "fifo", "head", "shadow", "donate"};
    return p <= DONATE ? names[p] : "invalid";
}
static int cmp(const void *a, const void *b)
{
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}
static uint64_t percentile(const uint64_t *a, unsigned n, unsigned per_thousand)
{
    return a[((uint64_t)n * per_thousand + 999) / 1000 - 1];
}
#define NUM(key, val) printf(",\"" #key "\":%llu", (unsigned long long)(val))
int report(struct lab *l)
{
    struct shared *m = l->m;
    struct scheduler *s = l->s;
    struct config *c = &l->cfg;
    struct context *ctx = &m->ctx;
    unsigned n = c->samples;
    uint64_t total = (uint64_t)(n + c->warm) * 2 * c->sched.depth;
    uint64_t sum = 0;
    struct record all = {0};
    for (unsigned i = 0; i < MEMBERS; i++) {
        struct record *r = &s->role[i];
        if (!r->tid)
            continue;
        sum += ctx->b.by_role[i];
        if (s->cfg.policy >= FIFO && !r->runs) {
            fprintf(stderr, "no sched_ext callbacks for role %u\n", i);
            return 1;
        }
#define ADD(f) all.f += r->f
        ADD(front);
        ADD(candidates);
        ADD(short_slice);
        ADD(empty);
        ADD(expired);
        ADD(invalid);
        ADD(limited);
        ADD(wakes);
        ADD(enqueues);
        ADD(clock_errors);
#undef ADD
    }
    if (c->sched.policy != FAIR &&
        (ctx->holder || ctx->phase != HELD || ctx->level || ctx->accepts != total ||
         ctx->offers != total || ctx->returns * 2 != total || ctx->b.total != sum ||
         ctx->b.overrun > sum)) {
        fprintf(stderr, "ledger did not reconcile\n");
        return 1;
    }
    if (s->wrong_cpu || all.invalid || (c->probe && !m->progress)) {
        fprintf(stderr, "wrong CPU, invalid offer, or no probe progress\n");
        return 1;
    }
    if (c->raw) {
        FILE *f = fopen(c->raw, "wx");
        if (!f) {
            perror(c->raw);
            return 1;
        }
        for (unsigned i = 0; i < n; i++)
            fprintf(f, "%" PRIu64 "\n", m->ns[i]);
        if (ferror(f) || fclose(f)) {
            fprintf(stderr, "raw write failed\n");
            return 1;
        }
    }
    qsort(m->ns, n, sizeof(uint64_t), cmp);
    struct utsname u = {0};
    uname(&u);
    printf("{\"version\":1,\"kernel\":\"%s\",\"transport\":\"%s\",\"policy\":\"%s\"", u.release,
           c->kind == SLOT ? "slot" : (c->kind == DEVICE ? "device" : "packet"),
           policy_name(s->cfg.policy));
    NUM(samples, n);
    NUM(warmup, c->warm);
    NUM(cpu, s->cfg.cpu);
    NUM(depth, s->cfg.depth);
    NUM(work_ns, c->work_ns);
    NUM(quota_ns, s->cfg.quota_ns);
    NUM(period_ns, c->period_ns);
    NUM(slice_ns, s->cfg.slice_ns);
    NUM(detached, c->detach);
    NUM(probe, c->probe);
    NUM(probe_gap_ns, m->max_gap);
    NUM(probe_progress, m->progress);
    NUM(elapsed_ns, m->elapsed);
    NUM(rpc_per_s, m->elapsed ? 1000000000ULL * n / m->elapsed : 0);
    NUM(p50_ns, percentile(m->ns, n, 500));
    NUM(p95_ns, percentile(m->ns, n, 950));
    NUM(p99_ns, percentile(m->ns, n, 990));
    NUM(p999_ns, percentile(m->ns, n, 999));
    NUM(max_ns, m->ns[n - 1]);
    NUM(transfers, ctx->accepts);
    NUM(returns, ctx->returns);
    NUM(spent_ns, ctx->b.total);
    NUM(overrun_ns, ctx->b.overrun);
    NUM(window_spent_ns, ctx->b.spent);
    NUM(remaining_ns, remaining(&ctx->b));
    NUM(windows, ctx->b.windows);
    NUM(crossings, ctx->b.crossing);
    NUM(cpu_gt_wall, ctx->b.clock_clamps);
    NUM(enqueues, all.enqueues);
    NUM(wakes, all.wakes);
    NUM(candidates, all.candidates);
    NUM(head, all.front);
    NUM(capped, all.short_slice);
    NUM(depleted, all.empty);
    NUM(expired, all.expired);
    NUM(credit_denials, all.limited);
    NUM(class_opportunities, s->opportunities);
    NUM(class_adjacent, s->adjacent);
    NUM(trace, s->tracing);
    NUM(switch_opportunities, s->switches);
    NUM(switch_direct, s->direct);
    NUM(switch_excluded, s->interrupted);
    NUM(trace_errors, s->trace_errors);
    NUM(preempted, s->preempted);
    NUM(clock_errors, all.clock_errors);
    printf(",\"roles\":[");
    for (unsigned i = 0; i < MEMBERS; i++) {
        struct record *r = &s->role[i];
        if (!r->tid)
            continue;
        printf("%s{\"role\":%u", i ? "," : "", i);
        NUM(tid, r->tid);
        NUM(cpu_ns, m->cpu_used[i]);
        NUM(charged_ns, ctx->b.by_role[i]);
        NUM(runs, r->runs);
        NUM(stops, r->stops);
        NUM(selected_ns, r->selected_ns);
        NUM(candidates, r->candidates);
        NUM(head, r->front);
        putchar('}');
    }
    puts("]}");
    return fflush(stdout) != 0 || ferror(stdout);
}
