/* Narrow conversion oracle for the bundled Steim-2 GEOFON records.
 * Build against EarthScope libmseed 3.1.9. Always verifies decoded samples. */
#include <libmseed.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "usage: repack SOURCE.ms2 TARGET.ms3\n");
        return EXIT_FAILURE;
    }
    FILE *out = fopen(argv[2], "wb");
    if (!out) { perror(argv[2]); return EXIT_FAILURE; }
    MS3Record *input = NULL, *back = NULL;
    char buffer[65536];
    int result = 0, records = 0;
    int64_t total = 0;
    while ((result = ms3_readmsr(&input, argv[1], MSF_UNPACKDATA, 0)) == MS_NOERROR) {
        if (input->formatversion != 2 || input->encoding != 11 || input->sampletype != 'i') break;
        int size = msr3_repack_mseed3(input, buffer, sizeof(buffer), 0);
        if (size < 0 || msr3_parse(buffer, (uint64_t)size, &back,
                                   MSF_VALIDATECRC | MSF_UNPACKDATA, 0) != MS_NOERROR) break;
        if (back->formatversion != 3 || back->numsamples != input->numsamples ||
            back->numsamples != input->samplecnt || back->sampletype != 'i' ||
            back->starttime != input->starttime || back->samprate != input->samprate ||
            strcmp(back->sid, input->sid) ||
            memcmp(back->datasamples, input->datasamples, (size_t)back->numsamples * sizeof(int32_t))) break;
        if (fwrite(buffer, 1, (size_t)size, out) != (size_t)size) break;
        printf("%s start_unix_ns=%" PRId64 " rate=%.12g samples=%" PRId64 " decoded_equal=yes\n",
               back->sid, back->starttime, back->samprate, back->samplecnt);
        total += back->samplecnt;
        ++records;
    }
    ms3_readmsr(&input, NULL, 0, 0);
    msr3_free(&back);
    int closed = fclose(out);
    if (result != MS_ENDOFFILE || !records || closed != 0) {
        fprintf(stderr, "Failed after %d verified records\n", records);
        remove(argv[2]);
        return EXIT_FAILURE;
    }
    printf("%d records, %" PRId64 " integer samples, every value identical\n", records, total);
    return EXIT_SUCCESS;
}
