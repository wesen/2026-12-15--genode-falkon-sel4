/* What a use of an MMX register without emms does to the next remainders.
 * gcc -O2 05-x87-after-mmx.c -o /tmp/x && /tmp/x
 * The instructions are those of the crashed program. */
#include <stdio.h>

struct state { unsigned control, status, tags, rest[4]; };

static void show(const char *when)
{
    struct state s;
    __asm__ volatile("fnstenv %0; fldenv %0" : "+m"(s));
    char used[9] = "";
    for (int r = 0; r < 8; r++) used[r] = (s.tags >> 2 * r & 3) == 3 ? '.' : 'x';
    printf("%-28s top %u, registers 0 to 7: %s, stack fault %u\n", when, s.status >> 11 & 7, used, s.status >> 6 & 1);
}
static double remainder_x87(double a, double b)
{
    double result;
    __asm__ volatile("fldl %2\n fldl %1\n 1: fprem\n fnstsw %%ax\n testb $4, %%ah\n jnz 1b\n fstp %%st(1)\n fstpl %0"
                     : "=m"(result) : "m"(a), "m"(b) : "ax");
    return result;
}
int main(void)
{
    volatile double a = 5.5, b = 2;
    volatile long glyphs = 0x0102030405060708;
    show("start");
    printf("5.5 %% 2 = %g\n", remainder_x87(a, b));
    for (int paint = 1; paint <= 2; paint++) {
        __asm__ volatile("movq %0, %%mm0\n movq2dq %%mm0, %%xmm0" : : "m"(glyphs) : "xmm0");
        show("after a move through mm0");
        for (int i = 0; i < 3; i++) printf("5.5 %% 2 = %g\n", remainder_x87(a, b));
        show("after three remainders");
    }
    double nan = 0.0 / (b - 2);
    int digit;
    __asm__("cvttsd2si %1, %0" : "=r"(digit) : "x"(nan));
    printf("NaN as an int: %d\n", digit);
    __asm__ volatile("movq %0, %%mm0\n emms" : : "m"(glyphs));
    show("after mm0 and emms");
    printf("5.5 %% 2 = %g\n", remainder_x87(a, b));
}
