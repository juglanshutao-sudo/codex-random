#include <stdlib.h>
#include <stdio.h>

static int grade(int value) {
    if (value < 0) {
        return -1;
    }
    if (value < 10) {
        return 1;
    }
    return 2;
}

int main(int argc, char **argv) {
    for (int i = 1; i < argc; ++i) {
        printf("%d\n", grade(atoi(argv[i])));
    }
    return 0;
}
