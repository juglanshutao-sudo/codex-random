#include <stdio.h>

/* A tiny release artifact maintained alongside its own line table. */
int scale_ticks(int tick) {
    return 4 * tick + 2;
}

int main(void) {
    printf("%d\n", scale_ticks(10));
    return 0;
}
