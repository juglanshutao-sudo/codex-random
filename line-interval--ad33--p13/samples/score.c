#include "score.h"

int score(int value)
{
    if (value > 0)
        return value * 2;
    return 1 - value;
}
