// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "loader.h"
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include <sys/utsname.h>

#ifdef WITH_SCX
/* Use distro headers when available. A minimal public ABI subset also
 * supports building against just the libbpf.so.1 runtime on a lab host. */
#if __has_include(<bpf/libbpf.h>) && __has_include(<bpf/bpf.h>)
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#else
struct bpf_object_open_opts;
struct bpf_program;
extern struct bpf_object *bpf_object__open_file(const char *, const struct bpf_object_open_opts *);
extern struct bpf_map *bpf_object__find_map_by_name(const struct bpf_object *, const char *);
extern struct bpf_program *bpf_object__find_program_by_name(const struct bpf_object *,
                                                            const char *);
extern int bpf_program__set_autoload(struct bpf_program *, bool);
extern struct bpf_link *bpf_program__attach_raw_tracepoint(const struct bpf_program *,
                                                           const char *);
extern int bpf_object__load(struct bpf_object *);
extern void bpf_object__close(struct bpf_object *);
extern int bpf_map__fd(const struct bpf_map *);
extern unsigned bpf_map__value_size(const struct bpf_map *);
extern int bpf_map_update_elem(int, const void *, const void *, unsigned long long);
extern struct bpf_link *bpf_map__attach_struct_ops(const struct bpf_map *);
extern int bpf_link__destroy(struct bpf_link *);
extern long libbpf_get_error(const void *);
#endif

static int read_word(const char *path, const char *expected)
{
    char s[128];
    FILE *f = fopen(path, "r");
    if (!f)
        return 0;
    int ok = fscanf(f, "%127s", s) == 1 && !strcmp(s, expected);
    fclose(f);
    return ok;
}
int scx_active(void)
{
    return read_word("/sys/kernel/sched_ext/state", "enabled") &&
           read_word("/sys/kernel/sched_ext/root/ops", RPC_NAME);
}
static struct bpf_object *parse(const char *file)
{
    struct bpf_object *obj = bpf_object__open_file(file, NULL);
    if (libbpf_get_error(obj))
        return NULL;
    if (!bpf_object__find_program_by_name(obj, "rpc_switch"))
        goto bad;
    const char *names[] = {"rpc_select", "rpc_enqueue", "rpc_running", "rpc_stopping"};
    for (unsigned i = 0; i < 4; i++)
        if (!bpf_object__find_program_by_name(obj, names[i]))
            goto bad;
    struct bpf_map *map = bpf_object__find_map_by_name(obj, "state");
    if (!map || bpf_map__value_size(map) != sizeof(struct scheduler) ||
        !bpf_object__find_map_by_name(obj, "members") ||
        !bpf_object__find_map_by_name(obj, "rpc_ops"))
        goto bad;
    return obj;
bad:
    fprintf(stderr, "BPF object and runner disagree. Rebuild both.\n");
    bpf_object__close(obj);
    return NULL;
}
int inspect(const char *file)
{
    struct bpf_object *p = parse(file);
    if (!p)
        return 1;
    bpf_object__close(p);
    printf("ELF OK: 4 callbacks, switch trace, 3 maps, state ABI %zu bytes. No kernel load.\n",
           sizeof(struct scheduler));
    return 0;
}
int scx_open(struct loader *l, const char *file, struct scheduler **out, int tracing)
{
    struct utsname u;
    if (uname(&u) || strcmp(u.machine, "x86_64") || strncmp(u.release, "6.18", 4) ||
        (u.release[4] >= '0' && u.release[4] <= '9')) {
        fprintf(stderr, "Live policy is pinned to x86-64 Linux 6.18.x. Use make qemu.\n");
        return -1;
    }
    if (!read_word("/sys/kernel/sched_ext/state", "disabled") ||
        access("/sys/kernel/btf/vmlinux", R_OK)) {
        fprintf(stderr, "Need idle sched_ext and visible kernel BTF. Use the 6.18 guest.\n");
        return -1;
    }
    struct rlimit lim = {RLIM_INFINITY, RLIM_INFINITY};
    (void)setrlimit(RLIMIT_MEMLOCK, &lim);
    l->obj = parse(file);
    if (!l->obj)
        return -1;
    struct bpf_program *trace = bpf_object__find_program_by_name(l->obj, "rpc_switch");
    if (bpf_program__set_autoload(trace, !!tracing) || bpf_object__load(l->obj))
        return -1;
    l->members_fd = bpf_map__fd(bpf_object__find_map_by_name(l->obj, "members"));
    l->ops = bpf_object__find_map_by_name(l->obj, "rpc_ops");
    int fd = bpf_map__fd(bpf_object__find_map_by_name(l->obj, "state"));
    void *p = mmap(NULL, sizeof(struct scheduler), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (p == MAP_FAILED) {
        perror("mmap state");
        return -1;
    }
    *out = p;
    return 0;
}
int scx_attach(struct loader *l, struct scheduler *s)
{
    for (unsigned i = 0; i < MEMBERS; i++) {
        unsigned tid = s->role[i].tid;
        if (tid && bpf_map_update_elem(l->members_fd, &tid, &i, 1)) {
            perror("register tid");
            return -1;
        }
    }
    if (s->tracing) {
        struct bpf_program *prog = bpf_object__find_program_by_name(l->obj, "rpc_switch");
        l->trace = bpf_program__attach_raw_tracepoint(prog, "sched_switch");
        if (libbpf_get_error(l->trace)) {
            l->trace = NULL;
            perror("sched_switch trace");
            return -1;
        }
    }
    l->link = bpf_map__attach_struct_ops(l->ops);
    if (libbpf_get_error(l->link)) {
        l->link = NULL;
        perror("attach struct_ops");
        return -1;
    }
    if (!scx_active()) {
        fprintf(stderr, "Cannot verify active caprpc scheduler\n");
        return -1;
    }
    return 0;
}
void scx_detach(struct loader *l)
{
    if (l->link) {
        bpf_link__destroy(l->link);
        l->link = NULL;
    }
    if (l->trace) {
        bpf_link__destroy(l->trace);
        l->trace = NULL;
    }
}
void scx_close(struct loader *l, struct scheduler *s)
{
    scx_detach(l);
    if (s)
        munmap(s, sizeof(*s));
    if (l->obj)
        bpf_object__close(l->obj);
}
#else
int inspect(const char *file)
{
    (void)file;
    fprintf(stderr,
            "This binary has no scheduler support. Run make scx and use build/caprpc-scx.\n");
    return 1;
}
int scx_open(struct loader *l, const char *file, struct scheduler **s, int tracing)
{
    (void)tracing;
    (void)l;
    (void)s;
    return -inspect(file);
}
int scx_attach(struct loader *l, struct scheduler *s)
{
    (void)l;
    (void)s;
    return -1;
}
int scx_active(void)
{
    return 0;
}
void scx_detach(struct loader *l)
{
    (void)l;
}
void scx_close(struct loader *l, struct scheduler *s)
{
    (void)l;
    (void)s;
}
#endif
