/* /init of a guest with any kernel: runs 02-costs of GENODE-069 with the mechanisms that need no module. */
#include <stdio.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/wait.h>
#include <sys/utsname.h>
#include <unistd.h>
static void run(char *const argv[]) { pid_t p = fork(); if (!p) execv(argv[0], argv), _exit(1); waitpid(p, NULL, 0); }
int main(void)
{
    struct utsname u;
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    uname(&u);
    printf("KERNEL %s\n", u.release), fflush(stdout);
    run((char *[]){"/switch", "1", NULL});
    run((char *[]){"/costs", "slot", "socket", "genode-kept", "genode", NULL});
    sync();
    reboot(RB_POWER_OFF);
}
