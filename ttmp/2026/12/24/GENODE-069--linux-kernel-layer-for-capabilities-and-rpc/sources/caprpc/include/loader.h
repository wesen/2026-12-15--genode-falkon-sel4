/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef CAPRPC_LOADER_H
#define CAPRPC_LOADER_H
#include "policy.h"
struct loader {
    struct bpf_object *obj;
    struct bpf_link *link, *trace;
    struct bpf_map *ops;
    int members_fd;
};
int inspect(const char *file);
int scx_open(struct loader *, const char *file, struct scheduler **, int tracing);
int scx_attach(struct loader *, struct scheduler *);
int scx_active(void);
void scx_detach(struct loader *);
void scx_close(struct loader *, struct scheduler *);
#endif
