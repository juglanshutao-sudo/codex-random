/* Exchange one self-contained QOI image with the original C reference codec. */
#define QOI_IMPLEMENTATION
#include "qoi.h"

int main(int argc, char **argv) {
    qoi_desc desc;
    unsigned char *pixels;
    size_t count;
    int ok;
    FILE *raw;
    if (argc != 4) return 2;
    pixels = qoi_read(argv[1], &desc, 0);
    if (!pixels) return 3;
    raw = fopen(argv[2], "wb");
    if (!raw) {
        free(pixels);
        return 4;
    }
    count = (size_t)desc.width * desc.height * desc.channels;
    ok = fwrite(pixels, 1, count, raw) == count;
    if (fclose(raw) != 0) ok = 0;
    if (ok) ok = qoi_write(argv[3], pixels, &desc) > 0;
    free(pixels);
    return ok ? 0 : 5;
}
