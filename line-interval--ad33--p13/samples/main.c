#include "score.h"

int main(void)
{
    int a = score(4);
    int b = score(-2);
    return a + b == 11 ? 0 : 1;
}
