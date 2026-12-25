// SPDX-License-Identifier: GPL-2.0-only
/* Linux 6.18, little-endian x86-64. libbpf relocates BTF fields by name.
 * No task pointer escapes the callback. All enrolled tasks share one CPU. */
#include "policy.h"
#ifdef CAPRPC_SIM
#define SEC(name)
#define TASK_ATTR
#else
#define TASK_ATTR __attribute__((preserve_access_index))
#define SEC(name) __attribute__((section(name), used))
#endif
#define INLINE static __attribute__((always_inline)) inline
#define UINT(field, val) int(*field)[val]
typedef rpc_u32 u32;
typedef rpc_u64 u64;
typedef _Bool bool;

/* Only the accessed fields are needed for CO-RE. Constants and prototypes
 * below are pinned to include/linux/sched/ext.h + kernel/sched/ext.c. */
struct task_struct {
    int pid;
    u64 start_boottime;
} TASK_ATTR;
struct sched_ext_ops {
    int (*select_cpu)(struct task_struct *, int, u64);
    void (*enqueue)(struct task_struct *, u64);
    void (*running)(struct task_struct *);
    void (*stopping)(struct task_struct *, bool);
    u64 flags;
    char name[128];
};
#define SCX_OPS_SWITCH_PARTIAL (1ULL << 3)
#define SCX_ENQ_WAKEUP (1ULL << 0)
#define SCX_ENQ_HEAD (1ULL << 4)
#define SCX_DSQ_LOCAL ((1ULL << 63) | 2ULL)

#ifdef CAPRPC_SIM
#define lookup sim_lookup
#define time_ns sim_clock
#define cpu_id sim_cpu
void scx_bpf_dsq_insert(struct task_struct *, u64, u64, u64);
#else
static void *(*const lookup)(void *, const void *) = (void *)1;
static u64 (*const time_ns)(void) = (void *)5;
static u32 (*const cpu_id)(void) = (void *)8;
extern void scx_bpf_dsq_insert(struct task_struct *, u64, u64, u64)
    __attribute__((section(".ksyms")));
#endif

struct {
    UINT(type, 2); /* ARRAY */
    UINT(max_entries, 1);
    UINT(map_flags, 1 << 10); /* BPF_F_MMAPABLE */
    u32 *key;
    struct scheduler *value;
} state SEC(".maps");

struct {
    UINT(type, 1); /* HASH */
    UINT(max_entries, MEMBERS);
    u32 *key;
    u32 *value;
} members SEC(".maps");

INLINE struct scheduler *get_state(void)
{
    u32 zero = 0;
    return lookup(&state, &zero);
}
INLINE struct record *find_member(struct scheduler *s, struct task_struct *p, u32 *role)
{
    u32 tid = p->pid;
    u32 *index = lookup(&members, &tid);
    if (!index)
        return (void *)0;
    u32 i = *index;
    if (i >= MEMBERS)
        return (void *)0;
    struct record *r = &s->role[i];
    if (r->tid != tid)
        return (void *)0;
    u64 birth = p->start_boottime;
    if (!r->birth)
        r->birth = birth;
    if (r->birth != birth)
        return (void *)0;
    *role = i;
    return r;
}

/* struct_ops trampolines pass args as an array of 64-bit slots. */
SEC("struct_ops/rpc_select")
int rpc_select(u64 *ctx)
{
    /* Pinned threads can skip selection. Never insert from this hook. */
    return (int)ctx[1];
}

SEC("struct_ops/rpc_enqueue")
int rpc_enqueue(u64 *ctx)
{
    struct task_struct *p = (void *)ctx[0];
    u64 flags = ctx[1], slice = 1000000;
    struct scheduler *s = get_state();
    if (s) {
        u32 role = MEMBERS;
        struct record *r = find_member(s, p, &role);
        if (r) {
            r->enqueues++;
            slice = s->cfg.slice_ns;
            if (cpu_id() != s->cfg.cpu) {
                /* Startup and teardown can be initiated by a remote
                 * supervisor. Reject a remote handoff, not a barrier wake. */
                if (r->hint.ticket && (flags & SCX_ENQ_WAKEUP))
                    s->wrong_cpu++;
            } else if (flags & SCX_ENQ_WAKEUP) {
                r->wakes++;
                u64 old = r->candidates;
                enum action act = decide(&s->cfg, r, role, time_ns(), &s->credits, &slice);
                if (act == FRONT)
                    flags |= SCX_ENQ_HEAD;
                if (old != r->candidates) {
                    s->waiting_src = r->hint.src;
                    s->waiting_dst = role;
                    s->waiting_ticket = r->last;
                    if (s->tracing) {
                        u32 source = r->hint.src;
                        if (source < MEMBERS) {
                            s->trace_from = s->role[source].tid;
                            s->trace_to = r->tid;
                            s->trace_pending = 1;
                        }
                    }
                }
            }
        }
    }
    if (!slice || slice > 20000000ULL)
        slice = 1000000;
    scx_bpf_dsq_insert(p, SCX_DSQ_LOCAL, slice, flags);
    return 0;
}

SEC("struct_ops/rpc_running")
int rpc_running(u64 *ctx)
{
    struct scheduler *s = get_state();
    if (!s || cpu_id() != s->cfg.cpu)
        return 0;
    u32 role = MEMBERS;
    struct record *r = find_member(s, (void *)ctx[0], &role);
    if (s->observe_next) {
        if (role == s->waiting_dst)
            s->adjacent++;
        s->observe_next = 0;
    }
    if (!r)
        return 0;
    if (role == PROBE)
        s->credits = BURST;
    if (r->entered)
        r->clock_errors++;
    r->entered = time_ns();
    r->runs++;
    return 0;
}

SEC("struct_ops/rpc_stopping")
int rpc_stopping(u64 *ctx)
{
    struct scheduler *s = get_state();
    if (!s || cpu_id() != s->cfg.cpu)
        return 0;
    u32 role = MEMBERS;
    struct record *r = find_member(s, (void *)ctx[0], &role);
    if (!r)
        return 0;
    u64 now = time_ns();
    if (r->entered && now >= r->entered)
        r->selected_ns += now - r->entered;
    else
        r->clock_errors++;
    r->entered = 0;
    r->stops++;
    if (s->waiting_ticket && role == s->waiting_src) {
        if ((bool)ctx[1])
            s->preempted++;
        else {
            s->opportunities++;
            s->observe_next = 1;
        }
        s->waiting_ticket = 0;
    }
    return 0;
}

/* Optional diagnostic program. Watch exactly the first physical switch
 * following a validated wakeup on this CPU, including non-SCX tasks. */
#ifdef CAPRPC_SIM
#define READ_PID(dst, p) ((dst) = (p)->pid, 0)
#else
static long (*const read_kernel)(void *, u32, const void *) = (void *)113;
#define READ_PID(dst, p)                                                                           \
    read_kernel(&(dst), sizeof(dst), __builtin_preserve_access_index(&(p)->pid))
#endif
SEC("raw_tp/sched_switch")
int rpc_switch(u64 *ctx)
{
    struct scheduler *s = get_state();
    if (!s || !s->trace_pending || cpu_id() != s->cfg.cpu)
        return 0;
    struct task_struct *prev = (void *)ctx[1], *next = (void *)ctx[2];
    u32 src = 0, dst = 0;
    s->trace_pending = 0;
    if (READ_PID(src, prev) || READ_PID(dst, next)) {
        s->trace_errors++;
        return 0;
    }
    /* preempt, prev, next, prev_state. Require interruptible or
     * uninterruptible sleep. Never count exit or a runnable preemption. */
    if (ctx[0] || !(ctx[3] & 3) || s->trace_from != src) {
        s->interrupted++;
    } else {
        s->switches++;
        if (s->trace_to == dst)
            s->direct++;
    }
    return 0;
}

SEC(".struct_ops.link")
struct sched_ext_ops rpc_ops = {
    .select_cpu = (void *)rpc_select,
    .enqueue = (void *)rpc_enqueue,
    .running = (void *)rpc_running,
    .stopping = (void *)rpc_stopping,
    .flags = SCX_OPS_SWITCH_PARTIAL,
    .name = RPC_NAME,
};
char LICENSE[] SEC("license") = "GPL";
