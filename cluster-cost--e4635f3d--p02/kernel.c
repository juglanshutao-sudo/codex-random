/* Random-site Metropolis and single-cluster Wolff on a periodic square.
   Fixed transition counts determine observation times. Counter units are
   actual iterations over neighboring sites in the transition kernels. */
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
    int n, *spin, (*neighbor)[4], *queue, *member, *expanded;
    int energy, magnet, epoch;
    uint64_t state, draws, slots, flips;
    double bond, uphill4, uphill8;
} Chain;

/* SplitMix64; rejection gives unbiased site choices on nonsquare powers of 2. */
static uint64_t random_word(Chain *c) {
    uint64_t z = (c->state += UINT64_C(0x9e3779b97f4a7c15));
    c->draws++;
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}
static int site(Chain *c) {
    uint64_t n = (uint64_t)c->n, cutoff = -n % n, x;
    do { x = random_word(c); } while (x < cutoff);
    return (int)(x % n);
}
static double uniform(Chain *c) { return (random_word(c) >> 11) * 0x1p-53; }
static int total_energy(Chain *c) {
    int e = 0;
    for (int i=0; i<c->n; ++i)
        e -= c->spin[i]*(c->spin[c->neighbor[i][0]] + c->spin[c->neighbor[i][2]]);
    return e;
}
static void metro(Chain *c) {
    int i = site(c), sum = 0, s = c->spin[i];
    for (int d=0; d<4; ++d) sum += c->spin[c->neighbor[i][d]];
    c->slots += 4;
    int de = 2*s*sum;
    if (de <= 0 || uniform(c) < (de == 4 ? c->uphill4 : c->uphill8)) {
        c->energy += de;
        c->magnet -= 2*s;
        c->spin[i] = -s;
        c->flips++;
    }
}
static int wolff(Chain *c) {
    int root = site(c), s = c->spin[root], tail = 1, de = 0;
    int stamp = ++c->epoch;
    c->member[root] = stamp;
    c->queue[0] = root;
    for (int head=0; head<tail; ++head) {
        int i = c->queue[head];
        for (int d=0; d<4; ++d) {
            int j = c->neighbor[i][d];
            /* Sum local flip energies, then remove both contributions of
               each internal undirected bond at its second expansion. */
            de += 2*s*c->spin[j] - 4*(c->expanded[j] == stamp);
            if (c->member[j] != stamp && c->spin[j] == s && uniform(c)<c->bond) {
                c->member[j] = stamp;
                c->queue[tail++] = j;
            }
        }
        c->expanded[i] = stamp;
    }
    for (int k=0; k<tail; ++k) c->spin[c->queue[k]] = -s;
    c->energy += de;
    c->magnet -= 2*s*tail;
    c->slots += 4*(uint64_t)tail;
    c->flips += tail;
    return tail;
}
int main(int argc, char **argv) {
    if (argc != 10) return 2;
    int L=atoi(argv[1]), cluster=atoi(argv[3]), hot=atoi(argv[5]);
    int warm=atoi(argv[6]), blocks=atoi(argv[7]), stride=atoi(argv[8]);
    int audit=atoi(argv[9]);
    Chain c = {0};
    c.n=L*L;
    c.state=strtoull(argv[4], NULL, 10);
    double T=atof(argv[2]);
    c.bond=-expm1(-2/T);
    c.uphill4=exp(-4/T);
    c.uphill8=exp(-8/T);
    c.spin=calloc(c.n,sizeof(int));
    c.member=calloc(c.n,sizeof(int));
    c.expanded=calloc(c.n,sizeof(int));
    c.neighbor=calloc(c.n,sizeof(*c.neighbor));
    c.queue=calloc(c.n,sizeof(int));
    if (!c.spin || !c.member || !c.expanded || !c.neighbor || !c.queue) return 2;
    for (int i=0; i<c.n; ++i) {
        int x=i%L, y=i/L;
        c.neighbor[i][0]=y*L+(x+1)%L;
        c.neighbor[i][1]=y*L+(x+L-1)%L;
        c.neighbor[i][2]=((y+1)%L)*L+x;
        c.neighbor[i][3]=((y+L-1)%L)*L+x;
        c.spin[i]=hot && (random_word(&c)&1) ? -1:1;
        c.magnet+=c.spin[i];
    }
    c.energy=total_energy(&c);
    c.draws=0;
    clock_t start=clock();
    for (int block=-warm; block<blocks; ++block) {
        int64_t sum_e=0,sum_e2=0,sum_m=0,sum_m2=0;
        uint64_t slots0=c.slots, flips0=c.flips, draws0=c.draws;
        for (int k=0; k<stride; ++k) {
            if (cluster) wolff(&c); else metro(&c);
            if (block>=0) {
                sum_e+=c.energy;
                sum_e2+=(int64_t)c.energy*c.energy;
                sum_m+=abs(c.magnet);
                sum_m2+=(int64_t)c.magnet*c.magnet;
            }
            if (audit) {
                int m=0;
                for(int i=0; i<c.n; ++i) m+=c.spin[i];
                if(m!=c.magnet || c.energy!=total_energy(&c)) return 3;
            }
        }
        if (block==-1) {
            fprintf(stderr,"%" PRIu64 " %" PRIu64 " %" PRIu64 " %.9f ",
                    c.slots,c.flips,c.draws,(double)(clock()-start)/CLOCKS_PER_SEC);
            start=clock();
        }
        if (block>=0) {
            int64_t row[]={sum_e,sum_e2,sum_m,sum_m2,(int64_t)(c.slots-slots0),
                           (int64_t)(c.flips-flips0),(int64_t)(c.draws-draws0)};
            if (fwrite(row,sizeof(row),1,stdout)!=1) return 4;
        }
    }
    fflush(stdout);
    fprintf(stderr,"%.9f\n",(double)(clock()-start)/CLOCKS_PER_SEC);
    free(c.spin); free(c.neighbor); free(c.member); free(c.expanded); free(c.queue);
    return 0;
}
