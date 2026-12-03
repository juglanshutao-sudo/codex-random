/* Independent RNS1 wire peer for regression testing. C99, no zlib dependency.
 * emit: stdin bytes in {0,11,47,255}, write a deliberately skewed p=15 frame.
 * read: stdin valid RNS1 frame, write recovered bytes. Test ceiling is 1 MiB raw.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { L = 1 << 23, CAP = 1 << 20, FRAME_CAP = 2 * CAP + 796 };
static unsigned char raw[CAP], frame[FRAME_CAP];

static void fail(const char *message) { fprintf(stderr, "%s\n", message); exit(2); }
static size_t input(unsigned char *out, size_t cap) {
    size_t n = fread(out, 1, cap, stdin);
    if (ferror(stdin) || fgetc(stdin) != EOF) fail("test input exceeds capacity");
    return n;
}
static void output(const unsigned char *bytes, size_t n) {
    if (fwrite(bytes, 1, n, stdout) != n) fail("write error");
}
static uint32_t get(const unsigned char *p, unsigned width) {
    uint32_t n = 0;
    while (width) n = (n << 8) | p[--width];
    return n;
}
static void put(unsigned char *p, unsigned width, uint32_t n) {
    while (width--) { *p++ = n & 255u; n >>= 8; }
}
static uint32_t crc(const unsigned char *data, size_t n) {
    uint32_t x = UINT32_MAX;
    for (size_t i = 0; i < n; i++) {
        x ^= data[i];
        for (int b = 0; b < 8; b++) x = (x >> 1) ^ ((x & 1) ? UINT32_C(0xedb88320) : 0);
    }
    return ~x;
}

static void emit(void) {
    const unsigned symbols[] = {0, 11, 47, 255}, ends[] = {1, 2, 21, 32768};
    size_t n = input(raw, CAP), pos = FRAME_CAP, k = n ? 4 : 0;
    uint32_t state = L;
    for (size_t i = n; i > 0; i--) {
        unsigned j = 0;
        while (j < k && symbols[j] != raw[i-1]) j++;
        if (j == k) fail("native test model has no slot for symbol");
        unsigned base = j ? ends[j-1] : 0, freq = ends[j] - base;
        uint64_t next;
        for (;;) {
            next = (uint64_t)(state / freq) * 32768 + base + state % freq;
            if (next < (uint64_t)L * 256) break;
            frame[--pos] = state & 255u;
            state /= 256;
        }
        if (next < L) fail("invalid encoding interval");
        state = (uint32_t)next;
    }
    size_t digits = FRAME_CAP - pos, head = 20 + 3 * k;
    memmove(frame + head, frame + pos, digits);
    memcpy(frame, "RNS1", 4); frame[4] = 15; frame[5] = 0;
    put(frame+6, 2, k); put(frame+8, 4, n);
    put(frame+12, 4, digits); put(frame+16, 4, state);
    for (size_t j = 0; j < k; j++) {
        frame[20+3*j] = symbols[j];
        put(frame+21+3*j, 2, ends[j] - (j ? ends[j-1] : 0));
    }
    size_t trailer = head + digits;
    put(frame+trailer, 4, crc(raw, n));
    put(frame+trailer+4, 4, crc(frame, trailer+4));
    output(frame, trailer+8);
}

static void read_frame(void) {
    size_t len = input(frame, FRAME_CAP);
    if (len < 28 || memcmp(frame, "RNS1", 4) || frame[5]) fail("invalid RNS1 header");
    unsigned p = frame[4], k = get(frame+6, 2);
    uint32_t n = get(frame+8, 4), digits = get(frame+12, 4), state = get(frame+16, 4);
    size_t first = 20 + 3 * k;
    if (p < 1 || p > 15 || k > 256 || n > CAP || digits > 2*n ||
        (n == 0) != (k == 0) || state < L || state >= (uint32_t)L*256 ||
        len != first + digits + 8 || crc(frame, len-4) != get(frame+len-4,4))
        fail("invalid frame extent, model or checksum");
    unsigned total = 1u << p, ends[256], sum = 0;
    for (unsigned j = 0; j < k; j++) {
        unsigned f = get(frame+21+3*j, 2);
        if (!f || (j && frame[20+3*j] <= frame[17+3*j])) fail("invalid table entry");
        ends[j] = (sum += f);
    }
    if (k && sum != total) fail("invalid frequency total");
    size_t at = first;
    for (uint32_t i = 0; i < n; i++) {
        unsigned j = 0, slot = state % total;
        while (ends[j] <= slot) j++;
        unsigned base = j ? ends[j-1] : 0;
        raw[i] = frame[20+3*j];
        state = (state / total) * (ends[j] - base) + slot - base;
        while (state < L) {
            if (at == first + digits) fail("exhausted side stream");
            state = state * 256 + frame[at++];
        }
    }
    if (at != first+digits || state != L || crc(raw,n) != get(frame+len-8,4))
        fail("invalid terminal state, extent or content checksum");
    output(raw, n);
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "emit")) emit();
    else if (argc == 2 && !strcmp(argv[1], "read")) read_frame();
    else fail("usage: native emit|read");
    return 0;
}
