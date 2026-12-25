// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the optional device from the isolated guest. */
#include "caprpc_uapi.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#ifdef NDEBUG
#error Assertions must be enabled
#endif
_Static_assert(sizeof(struct cap_msg) == 48, "unexpected UAPI layout");
static uint64_t deadline(void)
{
    struct timespec t;
    assert(!clock_gettime(CLOCK_MONOTONIC, &t));
    return ((uint64_t)t.tv_sec + 3) * 1000000000 + t.tv_nsec;
}
static int session(void)
{
    int fd = open("/dev/caprpc", O_RDWR | O_CLOEXEC);
    assert(fd >= 0);
    return fd;
}
static uint64_t mint(int receiver, int client, unsigned id)
{
    struct cap_msg m = {.target_fd = client, .badge = id};
    assert(!ioctl(receiver, CAP_MINT, &m));
    return m.handle;
}
int main(void)
{
    int rx = session(), tx = session(), other = session();
    uint64_t h = mint(rx, tx, 91);
    struct cap_msg m = {.handle = h, .deadline_ns = deadline()};
    assert(ioctl(other, CAP_CALL, &m) < 0 && errno == ESTALE);
    assert(!ioctl(tx, CAP_DELETE, &m));
    uint64_t fresh = mint(rx, tx, 92);
    assert(h != fresh);
    assert(ioctl(tx, CAP_CALL, &m) < 0 && errno == ESTALE);
    m.handle = fresh;
    m.reserved = 1;
    assert(ioctl(tx, CAP_CALL, &m) < 0 && errno == EINVAL);
    m.reserved = 0;
    pid_t p = fork();
    assert(p >= 0);
    if (p == 0) {
        close(tx);
        struct cap_msg r = {.deadline_ns = deadline()};
        assert(!ioctl(rx, CAP_RECV, &r));
        assert(r.badge == 92 && r.word == 41 && r.token);
        r.word++;
        assert(!ioctl(rx, CAP_REPLY, &r));
        assert(ioctl(rx, CAP_REPLY, &r) < 0 && errno == ESTALE);
        _exit(0);
    }
    m.word = 41;
    m.badge = 100; /* Untrusted payload cannot select the received badge. */
    assert(!ioctl(tx, CAP_CALL, &m));
    assert(m.word == 42);
    int status;
    assert(waitpid(p, &status, 0) == p && !status);
    assert(!ioctl(rx, CAP_REVOKE));
    m.deadline_ns = deadline();
    assert(ioctl(tx, CAP_CALL, &m) < 0 && errno == ESTALE);
    m.handle = mint(rx, tx, 93);
    m.deadline_ns = 1;
    assert(ioctl(tx, CAP_CALL, &m) < 0 && errno == ETIMEDOUT);
    close(rx);
    m.deadline_ns = deadline();
    assert(ioctl(tx, CAP_CALL, &m) < 0 && errno == EPIPE);
    close(tx);
    close(other);
    puts("PASS: kernel badges, namespace, deletion, revoke, duplicate reply and close");
    return 0;
}
