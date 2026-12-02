/* Capture zlib's internal allocation lifetimes while overlapping compression jobs.
   Build locally with: cc -std=c99 -O2 -Wall -Wextra capture.c -lz -o capture */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <zlib.h>

enum { JOBS = 48, PAYLOAD = 2048 };

struct allocation {
    void *address;
    size_t bytes, birth, death;
};
static struct allocation *records;
static size_t count, reserved, tick;

struct job {
    z_stream stream;
    int end;
};
static struct job jobs[JOBS];

static void fail(const char *message) {
    fprintf(stderr, "capture: %s\n", message);
    exit(EXIT_FAILURE);
}

static voidpf observe_alloc(voidpf opaque, uInt items, uInt size) {
    (void)opaque;
    if (items && size > SIZE_MAX / items) fail("overflow in allocation");
    void *p = calloc(items, size);
    if (!p) fail("host allocation failed");
    if (count == reserved) {
        reserved = reserved ? reserved * 2 : 64;
        struct allocation *new_records = realloc(records, reserved * sizeof(*records));
        if (!new_records) fail("host allocation failed during recording");
        records = new_records;
    }
    records[count++] = (struct allocation){p, (size_t)items * size, tick++, 0};
    return p;
}

static void observe_free(voidpf opaque, voidpf address) {
    (void)opaque;
    if (!address) return;
    for (size_t i = count; i > 0; --i) {
        struct allocation *record = &records[i - 1];
        if (record->address == address) {
            record->death = tick++;
            record->address = NULL;
            free(address);
            return;
        }
    }
    fail("unmatched zlib free callback");
}

static void start(int id) {
    struct job *job = &jobs[id];
    job->stream.zalloc = observe_alloc;
    job->stream.zfree = observe_free;
    const int window = 10 + id % 6;
    const int memory = 2 + (id * 3) % 7;
    if (deflateInit2(&job->stream, 6, Z_DEFLATED, window, memory,
                     Z_DEFAULT_STRATEGY) != Z_OK) fail("deflateInit2");
    job->end = id + 1 + (id * 7) % 8;
}

static void finish(int id) {
    unsigned char input[PAYLOAD], output[PAYLOAD * 2], decoded[PAYLOAD];
    for (size_t i = 0; i < sizeof(input); ++i)
        input[i] = (unsigned char)((i * 13 + (i / 64) * id) % 251);
    z_stream *s = &jobs[id].stream;
    s->next_in = input;
    s->avail_in = sizeof(input);
    s->next_out = output;
    s->avail_out = sizeof(output);
    if (deflate(s, Z_FINISH) != Z_STREAM_END) fail("deflate");
    const uLong compressed = s->total_out;
    if (deflateEnd(s) != Z_OK) fail("deflateEnd");
    uLongf n = sizeof(decoded);
    if (uncompress(decoded, &n, output, compressed) != Z_OK ||
        n != sizeof(input) || memcmp(decoded, input, n)) fail("roundtrip mismatch");
}

int main(void) {
    for (int step = 0; step < JOBS + 8; ++step) {
        for (int id = 0; id < step && id < JOBS; ++id)
            if (jobs[id].end == step) finish(id);
        if (step < JOBS) start(step);
    }
    for (size_t i = 0; i < count; ++i)
        if (records[i].address || !records[i].death) fail("undrained trace");
    puts("id,arrival,departure,size");
    for (size_t i = 0; i < count; ++i)
        printf("z%zu,%zu,%zu,%zu\n", i, records[i].birth, records[i].death, records[i].bytes);
    fprintf(stderr, "zlib %s; %d verified roundtrips; %zu allocations; %zu callbacks\n",
            zlibVersion(), JOBS, count, tick);
    free(records);
    return 0;
}
