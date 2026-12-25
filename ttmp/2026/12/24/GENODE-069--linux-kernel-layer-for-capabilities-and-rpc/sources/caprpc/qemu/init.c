// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 in the disposable guest. No shell, network, disk or host share. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <unistd.h>

static int failed;
static int run(char *const args[], int want)
{
    pid_t p = fork();
    if (p < 0) {
        perror("fork");
        return 1;
    }
    if (!p) {
        execv(args[0], args);
        perror(args[0]);
        _exit(127);
    }
    int status = 0;
    while (waitpid(p, &status, 0) < 0) {
        if (errno == EINTR)
            continue;
        perror("waitpid");
        return 1;
    }
    if (!WIFEXITED(status) || WEXITSTATUS(status) != want) {
        printf("guest child returned status %d, expected exit %d\n", status, want);
        return 1;
    }
    return 0;
}
static void trial(const char *name, int want, char *const extras[])
{
    printf("CASE %s\n", name);
    char *args[48] = {"/build/caprpc-scx",
                      "--samples",
                      "96",
                      "--warmup",
                      "16",
                      "--cpu",
                      "0",
                      "--timeout-ms",
                      "10000",
                      "--run-seconds",
                      "60"};
    int n = 11;
    for (int i = 0; extras[i]; i++)
        args[n++] = extras[i];
    args[n] = NULL;
    failed |= run(args, want);
}
#define CASE(n, ...) trial(n, 0, (char *[]){__VA_ARGS__, NULL})
static void suite(void)
{
    failed |= run((char *[]){"/build/test", NULL}, 0);
    failed |= run((char *[]){"/build/caprpc-scx", "--inspect-bpf", NULL}, 0);
    CASE("packet", "--transport", "packet");
    CASE("slot", "--transport", "slot");
    CASE("nested", "--policy", "tracked", "--depth", "2", "--work-ns", "2000");
    CASE("fifo", "--policy", "fifo", "--probe");
    CASE("head", "--policy", "head", "--probe");
    CASE("shadow", "--policy", "shadow", "--probe", "--quota-us", "0");
    CASE("donate", "--policy", "donate", "--probe", "--depth", "2", "--work-ns", "2000",
         "--period-us", "10000", "--quota-us", "400");
    CASE("empty", "--policy", "donate", "--probe", "--quota-us", "0");
    CASE("trace", "--policy", "head", "--trace");
    CASE("detach", "--policy", "donate", "--detach");
    trial("dead", 1, (char *[]){"--policy", "tracked", "--kill-role", "1", NULL});
    trial("stalled", 1,
          (char *[]){"--policy", "tracked", "--stall-role", "1", "--timeout-ms", "120", NULL});
    CASE("recovered", "--policy", "tracked");
}
int main(void)
{
    if (getpid() != 1) {
        fputs("guest PID 1 only\n", stderr);
        return 2;
    }
    setbuf(stdout, NULL);
    if (mount("proc", "/proc", "proc", 0, NULL) || mount("sysfs", "/sys", "sysfs", 0, NULL) ||
        mount("devtmpfs", "/dev", "devtmpfs", 0, NULL)) {
        perror("mount");
        failed = 1;
    }
    struct utsname u = {0};
    uname(&u);
    printf("CAPRPC guest %s %s\n", u.machine, u.release);
    if (strncmp(u.release, "6.18", 4) || (u.release[4] >= '0' && u.release[4] <= '9') ||
        access("/sys/kernel/btf/vmlinux", R_OK) || access("/sys/kernel/sched_ext/state", R_OK)) {
        puts("Expected Linux 6.18 with sched_ext and BTF");
        failed = 1;
    }
    if (!failed)
        suite();
    int module = open("/kmod/caprpc.ko", O_RDONLY | O_CLOEXEC);
    if (module >= 0) {
        puts("CAPRPC_DEVICE_REQUESTED");
        if (syscall(SYS_finit_module, module, "", 0)) {
            perror("finit_module");
            failed = 1;
        } else {
            failed |= run((char *[]){"/build/device", NULL}, 0);
            failed |= run((char *[]){"/build/objects", "device", "128", NULL}, 0);
            CASE("device", "--transport", "device", "--depth", "2", "--policy", "donate");
            if (syscall(SYS_delete_module, "caprpc", O_NONBLOCK)) {
                perror("delete_module");
                failed = 1;
            }
        }
        close(module);
    }
    printf("CAPRPC_GUEST_%s\n", failed ? "FAIL" : "PASS");
    sync();
    reboot(RB_POWER_OFF);
    reboot(RB_AUTOBOOT);
    for (;;)
        pause();
}
