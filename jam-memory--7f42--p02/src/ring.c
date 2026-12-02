#include <stdint.h>
#include <stdlib.h>
#include <stddef.h>

/* SplitMix64 finalizer and Weyl sequence as specified by Sebastiano Vigna. */
static uint64_t next_bits(uint64_t *state) {
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

/* mem[t] is the total distance during transition t. The optional raster
   contains speeds + 1 after every transition, zero denotes an empty cell. */
int simulate(int length, int cars, int vmax, int steps, uint64_t seed,
             double moving_p, double stopped_p, int clustered,
             int64_t *mem, unsigned char *raster) {
    int *pos = malloc((size_t)cars * sizeof(*pos));
    int *vel = malloc((size_t)cars * sizeof(*vel));
    if (!pos || !vel) { free(pos); free(vel); return 1; }
    for (int i = 0; i < cars; ++i)
        pos[i] = clustered ? i : (int)((int64_t)i * length / cars);
    int64_t position_sum = 0;
    for (int i = 0; i < cars; ++i) {
        int gap = (i+1 == cars ? length : pos[i+1]) - pos[i] - 1;
        vel[i] = clustered ? 0 : (vmax < gap ? vmax : gap);
        position_sum += pos[i];
    }
    uint64_t state = seed;
    uint64_t move_cut = (uint64_t)(moving_p * 0x1p53);
    uint64_t stop_cut = (uint64_t)(stopped_p * 0x1p53);
    for (int t = 0; t < steps; ++t) {
        /* Keep all old positions intact until every next velocity exists. */
        for (int i = 0; i < cars; ++i) {
            int distance = pos[i+1 == cars ? 0 : i+1] - pos[i];
            if (distance <= 0) distance += length;
            uint64_t cut = vel[i] == 0 ? stop_cut : move_cut;
            int v = vel[i] < vmax ? vel[i]+1 : vmax;
            if (v >= distance) v = distance-1;
            uint64_t draw = next_bits(&state) >> 11;
            vel[i] = v - (v > 0 && draw < cut);
        }
        int64_t travel = 0, after = 0, wraps = 0;
        for (int i = 0; i < cars; ++i) {
            int x = pos[i] + vel[i];
            if (x >= length) { x -= length; ++wraps; }
            pos[i] = x; after += x; travel += vel[i];
            if (raster) raster[(size_t)t * length + x] = (unsigned char)(vel[i]+1);
        }
        if (travel != after - position_sum + wraps * length) {
            free(pos); free(vel); return 2;
        }
        position_sum = after;
        mem[t] = travel;
    }
    free(pos); free(vel); return 0;
}
