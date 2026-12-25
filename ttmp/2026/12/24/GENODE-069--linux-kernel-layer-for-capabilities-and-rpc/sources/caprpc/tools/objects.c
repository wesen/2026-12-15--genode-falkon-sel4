// SPDX-License-Identifier: GPL-2.0-only
/* Count descriptors for live objects separately from per-invocation timing. */
#define _GNU_SOURCE
#include "caprpc_uapi.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static int descriptors(void)
{
    DIR *dir = opendir("/proc/self/fd");
    if (!dir) {
        perror("proc");
        exit(1);
    }
    int count = -1; /* directory itself */
    struct dirent *d;
    while ((d = readdir(dir)))
        if (d->d_name[0] != '.')
            count++;
    closedir(dir);
    return count;
}
static unsigned long long now(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t))
        exit(1);
    return t.tv_sec * 1000000000ULL + t.tv_nsec;
}
int main(int argc, char **argv)
{
    int dev = argc == 3 && !strcmp(argv[1], "device");
    if (argc != 3 || (!dev && strcmp(argv[1], "packet"))) {
        fprintf(stderr, "usage: build/objects packet|device COUNT\n");
        return 2;
    }
    char *end;
    unsigned long n = strtoul(argv[2], &end, 10);
    if (*end || !n || n > 100000)
        return 2;
    int(*fd)[2] = calloc(n, sizeof *fd);
    if (!fd)
        return 1;
    int before = descriptors(), tx = -1, rx = -1, err = 0;
    unsigned long done = 0;
    unsigned long long start = now();
    if (dev) {
        tx = open("/dev/caprpc", O_RDWR | O_CLOEXEC);
        rx = open("/dev/caprpc", O_RDWR | O_CLOEXEC);
        if (tx < 0 || rx < 0) {
            perror("device");
            return 1;
        }
    }
    for (; done < n; done++) {
        struct cap_msg m = {.badge = done + 1, .target_fd = tx};
        int rc = dev ? ioctl(rx, CAP_MINT, &m)
                     : socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0, fd[done]);
        if (rc < 0) {
            err = errno;
            break;
        }
    }
    unsigned long long create = now() - start;
    int live = descriptors() - before;
    start = now();
    if (dev) {
        close(tx);
        close(rx);
    } else
        for (unsigned long i = 0; i < done; i++) {
            close(fd[i][0]);
            close(fd[i][1]);
        }
    unsigned long long destroy = now() - start;
    free(fd);
    printf("kind=%s requested=%lu created=%lu errno=%d live_fds=%d create_ns=%llu close_ns=%llu\n",
           argv[1], n, done, err, live, create, destroy);
    return descriptors() != before || err != 0;
}
