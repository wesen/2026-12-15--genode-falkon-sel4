/* SPDX-License-Identifier: GPL-2.0-only WITH Linux-syscall-note */
/* Calls between processes with capabilities, for Genode on Linux.
 *
 * An open /dev/gcap is a session. It owns a table of handles, and a handle is only valid
 * in its own table. Handles are positive. 0 stands for "no capability".
 * Prototype. The interface changes without notice. */
#ifndef GCAP_H
#define GCAP_H
#include <linux/ioctl.h>
#include <linux/types.h>

#define GCAP_MAX_DATA 8192
#define GCAP_MAX_CAPS 4

/* Sending: size and caps say how much there is.
 * Receiving: size says how much fits, and both are set to what has arrived. */
struct gcap_message {
    __aligned_u64 data;
    __u32 size, caps;
    __u32 cap[GCAP_MAX_CAPS];
};
/* EINTR: a signal has arrived and pending is set. Repeat the same operation to go on waiting
 * for the same call. Only the thread that made it can do this. 0 makes a new call. */
struct gcap_call {
    __u32 handle, pending;
    struct gcap_message out, in;
};
/* Answer the open call answer_to, unless it is 0. Then wait for the next one, if wait is set.
 * from identifies the new call until it is answered, in any order and by any thread. */
struct gcap_serve {
    __u32 endpoint, wait;
    __u32 answer_to, from;
    __aligned_u64 badge; /* of the object that is called, as given to GCAP_OBJECT */
    struct gcap_message out, in;
};
struct gcap_object {
    __u32 endpoint, handle;
    __aligned_u64 badge;
};
struct gcap_drop {
    __u32 handle, count; /* how often the handle has arrived */
};
struct gcap_file {
    __u32 handle;
    __s32 fd;
};
struct gcap_grant {
    __s32 session;
    __u32 handle, there;
};

#define GCAP_ENDPOINT _IOR(0xc8, 1, __u32)               /* new endpoint */
#define GCAP_OBJECT _IOWR(0xc8, 2, struct gcap_object)   /* new object at an endpoint */
#define GCAP_CALL _IOWR(0xc8, 3, struct gcap_call)
#define GCAP_SERVE _IOWR(0xc8, 4, struct gcap_serve)
#define GCAP_DROP _IOW(0xc8, 5, struct gcap_drop)
#define GCAP_REVOKE _IOW(0xc8, 6, __u32)                 /* own object: nobody can use it any more */
#define GCAP_FILE _IOWR(0xc8, 7, struct gcap_file)       /* regular file or memfd to capability */
#define GCAP_OPEN _IOWR(0xc8, 8, struct gcap_file)       /* and back to a descriptor */
#define GCAP_GRANT _IOWR(0xc8, 9, struct gcap_grant)     /* put a handle into a session that I hold */
#endif
