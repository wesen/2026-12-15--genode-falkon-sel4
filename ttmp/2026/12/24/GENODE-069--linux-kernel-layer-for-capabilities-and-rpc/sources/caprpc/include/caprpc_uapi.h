/* SPDX-License-Identifier: GPL-2.0-only WITH Linux-syscall-note */
#ifndef CAPRPC_UAPI_H
#define CAPRPC_UAPI_H
#include <linux/ioctl.h>
#include <linux/types.h>

/* Prototype ABI for a one-word method. Each open creates one receiving
 * endpoint and a private table of outgoing CALL references. */
struct cap_msg {
    __aligned_u64 handle;
    __aligned_u64 token;
    __aligned_u64 badge;
    __aligned_u64 deadline_ns;
    __u32 word;
    __u32 target_fd;
    __u32 flags;
    __u32 reserved;
};
#define CAP_MINT _IOWR(0xc7, 1, struct cap_msg)
#define CAP_DELETE _IOW(0xc7, 2, struct cap_msg)
#define CAP_REVOKE _IO(0xc7, 3)
#define CAP_CALL _IOWR(0xc7, 4, struct cap_msg)
#define CAP_RECV _IOWR(0xc7, 5, struct cap_msg)
#define CAP_REPLY _IOW(0xc7, 6, struct cap_msg)
#define CAP_SLOTS 256
#endif
