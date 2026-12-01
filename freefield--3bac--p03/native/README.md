# Measured callback trace

The fixed panel asks about two synthetic families. This separate exploratory transfer case checks what the same score reports on the internal allocations of a real compression library. Johnstone and Wilson studied heap usage for eight C/C++ applications and discuss the limits of inferring application behavior from random streams. Their fragmentation measure and application evidence differ from Freefield's fixed-capacity rejection metric. The capture here addresses only trace provenance. [The Memory Fragmentation Problem: Solved?](https://www.cs.tufts.edu/~nr/cs257/archive/paul-wilson/fragsolved.pdf)

We consulted zlib's manual on `z_stream.zalloc`, `zfree` and `deflateInit2`, then ran the library with observation callbacks. Each allocation records the product of the library's requested item count and size and an object ID independent of its address. Duration is measured in callback events. Compression is single-threaded, with overlapping stream lifetimes. The 48 streams vary memory level and sliding-window size. A full decompression roundtrip verifies every compressed payload. Only compression-stream internal allocations are recorded. [zlib manual, structures usage](https://zlib.net/manual.html)

## Observed replay

On Linux with zlib 1.3.1, 48 successful roundtrips produced 240 allocations and 480 callbacks. Peak requested live payload was 795,136 bytes. At 75% of peak, both policies rejected 17 requests through insufficient total space and zero through fragmentation. Both admitted every request at 100% and 125%. This callback trace produced no advantage under the exploratory budgets. Expirations cluster because the test stream lifetime is 1 + (7 × stream ID modulo 8) scheduler steps. This schedule and the library's repetitive requests limit generalization.

The host had enough memory to collect the full original trace. Simulated refusals do not change zlib's subsequent offers. These results describe offline admission under an imposed budget. They do not model a real compressor recovering from out-of-memory conditions, timing, or memory used by the harness and decompressor.

## Reproduce from the project root

```sh
python3 -B native/analyze.py evidence/zlib-lifetimes.csv > measured-results.csv
diff evidence/zlib-results.csv measured-results.csv
cc -std=c99 -O2 -Wall -Wextra -Werror native/capture.c -lz -o capture
./capture > recaptured.csv
diff evidence/zlib-lifetimes.csv recaptured.csv
```

The first two commands need only Python. Recollecting requires a C99 compiler, zlib development headers and a linkable zlib. Other zlib builds, ABI layouts or versions may produce different allocation sizes and lifetimes. Check the runtime version from stderr. The capture code and measured trace are original, and zlib is externally linked.
