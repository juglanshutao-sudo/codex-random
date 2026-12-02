"""Record an irregular local wake-up latency trace as integer microseconds."""
from time import monotonic_ns, sleep

requested_ms = (1, 4, 2, 7, 3, 5, 2)
start = monotonic_ns()
print("time,value")
for i in range(40):
    requested = requested_ms[i % len(requested_ms)]
    before = monotonic_ns()
    sleep(requested / 1000)
    after = monotonic_ns()
    elapsed_us = (after - start) // 1000
    late_us = (after - before - requested * 1_000_000) // 1000
    print(f"{elapsed_us},{late_us}")
