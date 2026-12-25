/* What does a switch cost on one processor: between two threads of a process, and between two
 * processes? The difference is the change of the address space, with an IBPB if the kernel does one.
 * Needs no privileges. Runs on any Linux:  08-switch [processor] */
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static _Atomic uint32_t *turn;
static uint64_t now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
/* Takes every second turn. Yields until it has it. */
static void play(uint32_t me, uint32_t until)
{
    for (uint32_t i; (i = atomic_load(turn)) < until;)
        if (i % 2 == me) atomic_store(turn, i + 1);
        else sched_yield();
}
enum { TURNS = 200000 };
static void *other(void *arg) { play(1, TURNS); return arg; }

int main(int argc, char **argv)
{
    cpu_set_t set;
    CPU_ZERO(&set); CPU_SET(argc > 1 ? atoi(argv[1]) : 0, &set);
    if (sched_setaffinity(0, sizeof set, &set)) return perror("sched_setaffinity"), 1;
    turn = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    for (int round = 0; round < 3; round++) {
        pthread_t t;
        atomic_store(turn, 0);
        uint64_t start = now();
        pthread_create(&t, NULL, other, NULL);
        play(0, TURNS);
        pthread_join(t, NULL);
        double threads = (double)(now() - start) / TURNS;
        fflush(stdout);
        atomic_store(turn, 0);
        start = now();
        pid_t p = fork();
        if (!p) play(1, TURNS), _exit(0);
        play(0, TURNS);
        waitpid(p, NULL, 0);
        double processes = (double)(now() - start) / TURNS;
        /* and a system call that switches to nobody */
        start = now();
        for (int i = 0; i < TURNS; i++) sched_yield();
        printf("SWITCH threads %5.0f ns  processes %5.0f ns  alone %5.0f ns\n", threads, processes, (double)(now() - start) / TURNS);
    }
}
