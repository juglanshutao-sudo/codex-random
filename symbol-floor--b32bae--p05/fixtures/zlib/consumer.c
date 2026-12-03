#include <zlib.h>

uLong sample(z_off_t length)
{
    uLong bound = compressBound((uLong) length);
#ifdef USE_COMBINE
    bound += crc32_combine_gen(length);
#endif
    return bound;
}
